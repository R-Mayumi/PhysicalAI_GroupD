"""Slow loop and admission checks. No ROS dependency or publication."""
import json
import math
import time

SYSTEM = """You are a high-level planner. Examine the user's goal and constraints, observed facts and uncertainty, available registered skills and expected state changes, and any previous result or denial. Decide whether the goal is evidenced. You have no execution authority. Return one JSON object with choice, parameters, reason_summary, expected_effect. Use only FORWARD, WAIT, TASK_COMPLETE. FORWARD requires parameters {"distance_m":0.5}; otherwise use {}. Respond concisely. Do not invent facts."""

def parse(raw):
    d=json.loads(raw)
    if type(d)!=dict or set(d)!={"choice","parameters","reason_summary","expected_effect"}:
        raise ValueError("decision keys")
    c=d["choice"]
    if c not in ("FORWARD","WAIT","TASK_COMPLETE") or d["parameters"]!=({"distance_m":.5} if c=="FORWARD" else {}):
        raise ValueError("unregistered decision or parameters")
    if any(not isinstance(d[k],str) or not d[k].strip() for k in ("reason_summary","expected_effect")):
        raise ValueError("missing rationale")
    return d

def freshness(snapshot, live, ros, busy=False):
    now=time.monotonic_ns()
    if snapshot["session_id"]!=live["session_id"] or live["revision"]<snapshot["revision"]:
        return "SESSION_OR_REVISION"
    if busy:
        return "BUSY"
    if (not 0<=now-live["monotonic_ns"]<=600_000_000 or
        not 0<=now-live["timestamp_ns"]-(now-time.time_ns())<=600_000_000 or
        not ros or not 0<=now-int(float(ros["time_monotonic"])*1e9)<=600_000_000):
        return "OBSERVATION_STALE"
    if live["scene_revision"]!=snapshot["scene_revision"]:
        return "SCENE_CHANGED"
    if not live["available"] or live["geometry"]["intersects"]:
        return "CORRIDOR_UNAVAILABLE"
    if math.dist(snapshot["robot"],live["robot"])>.05 or abs(snapshot["rpy"][2]-live["rpy"][2])>.1:
        return "ROBOT_STATE_CHANGED"
    if (abs(live["rpy"][2])>.17 or max(map(abs,live["rpy"][:2]))>.2 or live["robot"][2]<.30 or
        math.hypot(*live["velocity"][:2])>.01 or not .30<float(ros["z"])<.55):
        return "ROBOT_POSE_OR_SPEED"
    return "ACCEPTED"
