"""Publish and consume the unchanged Group D DetectionResult envelope."""
import hashlib
import json
import math
from pathlib import Path
import sys
import time

from jsonschema import Draft202012Validator
# Humble message-generated code uses the system NumPy. Keep the contract venv first.
import os
sys.path.append(os.environ["DTEAM_ROS_PYTHON_SITE"])
import rclpy
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

from common import ANGLES, FRAME, MAX_RANGE, ORIGIN, SOURCE, WORLD, append, fresh, header, read, write

out, contract = map(Path, sys.argv[1:3])
role = sys.argv[3]
schema = read(contract)
def validator(kind):
    return Draft202012Validator({**schema, "oneOf":[{"$ref":"#/$defs/"+kind}]})

detection_schema = validator("DetectionResult")
world_schema = validator("WorldState")
qos = QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=10, reliability=ReliabilityPolicy.RELIABLE,
                 durability=DurabilityPolicy.VOLATILE)
topic = "/groupd/detection"

def beam(angle, raw):
    valid = isinstance(raw,(int,float)) and math.isfinite(raw)
    if valid and raw == -1:
        state = "NO_HIT"
    elif valid and .02 <= raw <= MAX_RANGE:
        state = "HIT"
    else:
        state = "UNKNOWN"
    return dict(yaw_deg=angle, raw_m=raw, distance_m=raw if state=="HIT" else None,
                state=state, valid=state!="UNKNOWN")

def return_message(meta, ray):
    angle=math.radians(ray["yaw_deg"])
    dist=ray["distance_m"]
    xyz=(ORIGIN[0]+dist*math.cos(angle), ORIGIN[1]+dist*math.sin(angle), ORIGIN[2])
    return {**header(meta["timestamp_ns"],FRAME), "source":SOURCE, "label":"range_return",
            "confidence":1.0,"valid":True,"bbox_px":None,"position_m":dict(zip("xyz",xyz))}

def wire_log(kind, serialized, timestamp, **data):
    append(out/f"{kind}.jsonl", dict(wire=serialized, sha256=hashlib.sha256(serialized.encode()).hexdigest(),
           receive_or_send_wall_ns=timestamp, **data))

def publish(node):
    pub=node.create_publisher(String,topic,qos)
    write(out/"publisher.ready", True)
    for index in range(1,5):
        frame=out/"sensor"/f"{index}.json"
        while not frame.exists() or pub.get_subscription_count()!=1:
            if (out/"stop.request").exists(): return
            rclpy.spin_once(node, timeout_sec=.02)
        meta=read(frame)
        rays=[beam(angle,value) for angle,value in zip(ANGLES,meta.pop("raw_m"),strict=True)]
        messages=[return_message(meta,ray) for ray in rays if ray["state"]=="HIT"]
        meta.update(rays=rays,hit_count=len(messages),range_m=[.02,MAX_RANGE],
                    coverage="seven discrete horizontal rays; between rays and entire walking corridor unverified")
        append(out/"observation.jsonl",meta)
        write(out/"coverage"/f"{index}.json",meta)
        for value in messages:
            detection_schema.validate(value)
            serialized=json.dumps(value, ensure_ascii=False, separators=(",",":"))
            pub.publish(String(data=serialized))
            wire_log("publisher",serialized,time.time_ns(),revision=index,payload=value)
    while not (out/"done").exists() and not (out/"stop.request").exists():
        rclpy.spin_once(node,timeout_sec=.05)

def odom_detection(detection, robot):
    p=robot["pose"]
    origin=(p["x_m"],p["y_m"],robot["z_m"])
    coords=[detection["position_m"][k] for k in "xyz"]
    xyz=[p0+sum(u*v for u,v in zip(r,coords)) for p0,r in zip(origin,robot["rotation"])]
    return {**detection,"frame_id":WORLD,"position_m":dict(zip("xyz",xyz))}

def subscribe(node):
    received={}
    active={}
    revision=0
    def receive(msg):
        stamp=time.time_ns()
        try:
            obj=json.loads(msg.data)
            detection_schema.validate(obj)
            if (obj["source"]!=SOURCE or obj["frame_id"]!=FRAME or obj["clock"]!="system"
                or not obj["valid"] or obj["position_m"] is None or obj["label"]!="range_return"
                or not 0 <= stamp-obj["timestamp_ns"] <= 600_000_000):
                raise ValueError("SOURCE_FRAME_VALIDITY_OR_FRESHNESS")
            if obj["timestamp_ns"] <= active.get("timestamp_ns",0):
                raise ValueError("ALREADY_CONSUMED_SCAN")
        except Exception as exc:
            wire_log("subscriber",msg.data,stamp,accepted=False,reason=str(exc))
            return
        received.setdefault(obj["timestamp_ns"],[]).append(obj)
        wire_log("subscriber",msg.data,stamp,accepted=True,payload=obj,
                 age_ms=(stamp-obj["timestamp_ns"])/1e6)
    sub=node.create_subscription(String,topic,receive,qos)
    write(out/"subscriber.ready",True)
    graph=None
    while not (out/"done").exists() and not (out/"stop.request").exists():
        rclpy.spin_once(node,timeout_sec=.02)
        if graph is None:
            pubs=node.get_publishers_info_by_topic(topic)
            if pubs:
                graph=[dict(node=x.node_name,type=x.topic_type,reliability=x.qos_profile.reliability.name,
                            durability=x.qos_profile.durability.name,history=x.qos_profile.history.name,
                            depth=x.qos_profile.depth) for x in pubs]
                write(out/"topic_graph.json",graph)
        if active and not active["expired"] and not fresh(active):
            active["expired"]=True
            revision+=1
            expired={**active["world"],"objects":[],"obstacles":[],"valid":False,
                     "robot_state":{**active["world"]["robot_state"],"valid":False}}
            world_schema.validate(expired)
            append(out/"world.jsonl",dict(event="expiry",world_revision=revision,
                  observation_revision=active["revision"],timestamp_ns=time.time_ns(),world=expired))
        index=active.get("revision",0)+1
        path=out/"coverage"/f"{index}.json"
        if not path.exists():
            continue
        meta=read(path)
        stamp=meta["timestamp_ns"]
        objects=received.get(stamp,[])
        if not fresh(meta):
            raise RuntimeError(f"SCAN_STALE_OR_INCOMPLETE revision={index} expected={meta['hit_count']} received={len(objects)}")
        if len(objects)!=meta["hit_count"]:
            continue
        if meta["source"]!=SOURCE or meta["frame_id"]!=FRAME or meta["clock"]!="system" or meta["revision"]!=index:
            raise RuntimeError("SCAN_METADATA_MISMATCH")
        robot=meta["robot"]
        observed={**header(stamp,WORLD),"pose":robot["pose"],"velocity":robot["velocity"],
                  "mode":"OBSERVED_PARKED","error_code":None,"valid":True}
        mapped=[odom_detection(obj,robot) for obj in objects]
        world={**header(stamp,WORLD),"robot_state":observed,"objects":mapped,"obstacles":mapped,
               "valid":all(ray["valid"] for ray in meta["rays"])}
        world_schema.validate(world)
        age_ms=(time.monotonic_ns()-meta["mono_ns"])/1e6
        revision+=1
        event=dict(event="observation",world_revision=revision,observation_revision=index,
                   replaced_observation_revision=active.get("revision"),world=world,
                   scan=meta,ros_detection_count=len(objects),updated_age_ms=age_ms)
        append(out/"world.jsonl",event)
        write(out/"world_updates"/f"{index}.json",event)
        active={**meta,"world":world,"expired":False}
        received.pop(stamp,None)
    node.destroy_subscription(sub)

rclpy.init()
node=rclpy.create_node("scan01_" + role)
try:
    {"publisher":publish,"subscriber":subscribe}[role](node)
finally:
    node.destroy_node()
    rclpy.try_shutdown()
