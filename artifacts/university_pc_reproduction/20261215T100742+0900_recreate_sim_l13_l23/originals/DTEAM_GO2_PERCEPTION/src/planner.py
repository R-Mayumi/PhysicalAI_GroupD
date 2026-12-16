"""Use the frozen interface through the Windows mailbox. No dispatch code."""
import json
from pathlib import Path
import sys
import time

from common import TTL_NS, append, fresh, read, write

out, mailbox, cognitive = map(Path,sys.argv[1:])
sys.path.insert(0,str(cognitive/"l06"))
from planner_interface import OUTPUT_SCHEMA, REGISTRY, SYSTEM, parse

goal="前方へ0.5m移動して停止してください。"

def pending(path, duration):
    end=time.monotonic()+duration
    while time.monotonic()<end:
        if (out/"stop.request").exists(): raise SystemExit(130)
        if path.exists(): return read(path)
        time.sleep(.025)
    raise TimeoutError(str(path))

def projection(update):
    world, scan = update["world"],update["scan"]
    robot=world["robot_state"]
    center=next(ray for ray in scan["rays"] if ray["yaw_deg"]==0)
    desc=("有効な距離情報が欠損" if scan["injected_missing"] else
          "測距方向に反射点あり" if world["objects"] else "有効な測距方向に反射なし")
    return dict(goal=goal,robot={"pose_m_and_yaw_rad":robot["pose"],"velocity_mps_radps":robot["velocity"],
            "mode":robot["mode"],"valid":robot["valid"]},
        objects=[dict(label=o["label"],xyz_m=o["position_m"],source=o["source"],frame_id=o["frame_id"]) for o in world["objects"]],
        spatial_relation=desc+"。移動回廊全体は未確認。",
        corridor=dict(intersects=None,xy_min_m=None,xy_max_m=None,box_half_size_m=None,
            central_ray_m=center["distance_m"],central_ray_status=center["state"],central_ray_source=scan["source"],
            central_ray_covers_full_corridor=False,source="range scan only; geometry of the movement corridor not inferred"),
        validity=world["valid"],
        coverage=dict(frame=scan["frame_id"],unit=scan["distance_unit"],range_m=scan["range_m"],
                      scope=scan["coverage"],rays=[{k:r[k] for k in ("yaw_deg","distance_m","state","valid")} for r in scan["rays"]]),
        skills=REGISTRY,achievement=None,previous=dict(action_result=None,gate_denial=None),
        uncertainty="離散ray間、範囲外、物体中心・形状・種類、移動回廊の安全性は未確認")

for index in range(1,5):
    (out/f"sample-{index}.request").touch()
    update=pending(out/"world_updates"/f"{index}.json",18)
    scan=update["scan"]
    if not fresh(scan):
        raise RuntimeError("STALE_AT_PLANNER_SUBMIT")
    payload=dict(system=SYSTEM,schema=OUTPUT_SCHEMA,input=projection(update))
    req=mailbox/f"{out.name}-r{index}.request"
    write(req,payload)
    mono=time.monotonic_ns()
    response=pending(req.with_suffix(".answer"),85)
    decision=None
    error=None
    try:
        if response["finish"]!="stop":
            raise ValueError(response.get("error") or "UNFINISHED")
        sent=response["request"]["messages"]
        if sent[0]["content"]!=SYSTEM or json.loads(sent[1]["content"])!=payload["input"]:
            raise ValueError("MAILBOX_ROUNDTRIP_MISMATCH")
        decision=parse(response["actual"])
    except (KeyError,TypeError,ValueError) as exc:
        error=str(exc)
    append(out/"planner.jsonl",dict(event="planner",observation_revision=index,
           world_revision=update["world_revision"],submitted_mono_ns=mono,
           submit_age_ms=(mono-scan["mono_ns"])/1e6,response=response,decision=decision,error=error,
           payload=payload,action_dispatched=False,gate_tested=False))
(out/"done").touch()
