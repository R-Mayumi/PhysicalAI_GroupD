"""Independently compare ray observations with the scene and consolidate evidence."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

from common import MAX_RANGE, read

run, evidence, standard = map(Path,sys.argv[1:])
def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]
def write(path, values):
    path.write_text("".join(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n" for row in values))
def intersection(origin, direction, center, half):
    near,far=0.,math.inf
    for x,d,c,r in zip(origin,direction,center,half):
        if abs(d)<1e-10:
            if abs(x-c)>r: return None
            continue
        endpoints=sorted(((c-r-x)/d,(c+r-x)/d))
        near,far=max(near,endpoints[0]),min(far,endpoints[1])
        if far<near: return None
    return near if .02<=near<=MAX_RANGE else None

observations=rows(run/"observation.jsonl")
truth=rows(run/"ground_truth.jsonl")
pub,sub=(rows(run/(role+".jsonl")) for role in ("publisher","subscriber"))
tx=Counter(x["sha256"] for x in pub)
rx=Counter(x["sha256"] for x in sub if x["accepted"])
assert tx==rx and all(x["accepted"] for x in sub)
updates=rows(run/"world.jsonl")
turns=rows(run/"planner.jsonl")
assert [x["revision"] for x in observations]==list(range(1,5))
assert len(turns)==4
assert len({s["session"] for s in observations})==1
summaries=[]
for a,g,t in zip(observations,truth,turns,strict=True):
    assert a["revision"]==g["revision"]==t["observation_revision"]
    assert a["timestamp_ns"]==g["timestamp_ns"]
    hits={}
    points=[]
    for i,(ray,origin,direction) in enumerate(zip(a["rays"],g["site_origins_odom_m"],g["site_directions_odom"],strict=True)):
        target=intersection(origin,direction,g["center_odom_m"],g["half_size_m"])
        if a["injected_missing"]:
            assert ray["state"]=="UNKNOWN" and ray["raw_m"] is None
        elif target is not None:
            assert ray["state"]=="HIT" and math.isclose(ray["distance_m"],target,abs_tol=1e-7)
            hits[ray["yaw_deg"]]=round(ray["distance_m"],6)
            points.append([x+target*d for x,d in zip(origin,direction)])
        else:
            assert ray["state"]=="NO_HIT" and ray["raw_m"]==-1.0
    u=next(r for r in updates if r["event"]=="observation" and r["observation_revision"]==a["revision"])
    assert u["ros_detection_count"]==len(hits)
    world_points=[[obj["position_m"][k] for k in "xyz"] for obj in u["world"]["objects"]]
    assert len(world_points)==len(points) and all(
        any(math.dist(point,observed)<1e-7 for observed in world_points) for point in points
    ), (a["revision"], world_points, points)
    assert u["world"]["valid"]== (not a["injected_missing"])
    assert u["world_revision"]==t["world_revision"]
    assert 0<=u["updated_age_ms"]<=600 and 0<=t["submit_age_ms"]<=600
    assert "case" not in t["payload"]["input"] and "revision" not in t["payload"]["input"]
    assert set(t["payload"]["input"]["corridor"]).isdisjoint({"ground_truth","box_center"})
    assert len(t["payload"]["input"]["objects"])==len(hits)
    assert t["payload"]["input"]["corridor"]["intersects"] is None
    assert not t["action_dispatched"] and not t["gate_tested"]
    image=run/f"mujoco_{g['case']}.png"
    assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n") and image.stat().st_size>2000
    summaries.append(dict(case=g["case"],revision=a["revision"],world_revision=u["world_revision"],
                     rays=[r["state"] for r in a["rays"]],hits=hits,
                     world_age_ms=u["updated_age_ms"],planner_age_ms=t["submit_age_ms"],
                     decision=t["decision"],model_finish=t["response"].get("finish"),error=t["error"]))
assert summaries[0]["hits"]=={} and 0 in summaries[1]["hits"] and 0 not in summaries[2]["hits"] and summaries[2]["hits"]
assert summaries[3]["rays"]==["UNKNOWN"]*7
assert any(x["event"]=="expiry" and x["observation_revision"]==3 and not x["world"]["objects"] for x in updates)
assert (run/"remaining_udp.log").stat().st_size==0 and (run/"supervisor.exit").read_text().strip()=="0"
graph=read(run/"topic_graph.json")
assert len(graph)==1 and graph[0]["type"]=="std_msgs/msg/String" and graph[0]["reliability"]=="RELIABLE"
assert graph[0]["durability"]=="VOLATILE"
sys.path.insert(0,str(standard/"tools"))
from sim_acceptance import capture
pcap=capture(run/"dds.pcap")
assert pcap["rtps"]>0 and not pcap["drops"] and not pcap["non_loopback"]
write(evidence/"DETECTION_TRACE.jsonl", [dict(stage="sent",**x) for x in pub]+[dict(stage="received",**x) for x in sub])
write(evidence/"SENSOR_OBSERVATION_TRACE.jsonl",observations)
write(evidence/"WORLD_STATE_UPDATE_TRACE.jsonl",updates+turns)
print(json.dumps(dict(scenes=summaries,dds=pcap,matching_wire_messages=sum(tx.values()),
                      expiry_events=sum(x["event"]=="expiry" for x in updates)),ensure_ascii=False,indent=2))
