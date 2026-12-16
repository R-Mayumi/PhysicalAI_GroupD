"""Call the frozen admission function against audited snapshots without running an actuator."""
from contextlib import ExitStack
import copy
import csv
import importlib.util
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
session = Path(sys.argv[1])
output = Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=True)
standard = Path(os.environ["DTEAM_GO2_WORKSPACE"])
parts = root / "l06"
sys.path.insert(0, str(parts))
sys.argv = [str(parts / "live.py"), str(output), str(output), str(standard), "motion"]
module = importlib.util.spec_from_file_location("frozen_l06", parts / "live.py")
live = importlib.util.module_from_spec(module)
module.loader.exec_module(live)

def read(path):
    return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []

candidates = []
for directory in sorted(session.glob("trial-*")):
    for row in read(directory / "SAFETY_GATE_TRACE.jsonl"):
        if row.get("event") == "pre_dispatch" and row.get("reason") == "ACCEPTED":
            candidates.append((directory, row))
source, approved = candidates[0] if candidates else (None, None)
if source is None:
    source = next((root / "evidence/L06/raw").glob("run-motion-*XPqusD9O"))
    approved = next(r for r in read(source / "SAFETY_GATE_TRACE.jsonl") if r.get("event")=="pre_dispatch")
# Deliberately replay clocks so the unchanged production freshness function sees controlled ages.
before, latest, ros = approved["start"], approved["latest"], approved["ros"]
now = approved["mono_ns"]
wall = approved["utc_ns"]
proposal = {"skill_id": "FORWARD_050", "reason_summary": "入場経路の試験専用", "expected_effect": "試験要求"}
ok = json.dumps(proposal, ensure_ascii=False)

def verify(case, expected, *, start=before, current=latest, message=ros, mono=now,
           real=wall, raw=ok, busy=False, abnormal=False, metadata=None):
    parse_error = None
    try:
        decision = live.parse(raw)
    except (TypeError, ValueError) as exc:
        decision, parse_error = None, str(exc)
    with ExitStack() as stack:
        for fn, value in {"snapshot": current, "ros_latest": message, "fsm": "fixed stand"}.items():
            stack.enter_context(patch.object(live, fn, return_value=value))
        stack.enter_context(patch.object(live.time, "monotonic_ns", return_value=mono))
        stack.enter_context(patch.object(live.time, "time_ns", return_value=real))
        stack.enter_context(patch.dict(os.environ, {"ROS_DOMAIN_ID":"1", "ROS_LOCALHOST_ONLY":"1",
                                                    "RMW_IMPLEMENTATION":"rmw_fastrtps_cpp"}))
        request, reason = live.admit(case, decision, start, prior_abnormal=abnormal, busy=busy)
    live.emit("replay_outcomes.jsonl", "production_admission_replay", case=case, expected=expected,
              observed=reason, would_return_request=request is not None, parse_error=parse_error,
              source_session=source.name, external_metadata=metadata,
              physical_execution="not invoked by replay")
    assert reason==expected and (request is not None)==(expected=="ACCEPTED"), (case, reason)

def geometry_variant(value, known=True):
    changed = copy.deepcopy(latest)
    changed["geometry"]["intersects"] = value
    changed["available"] = int(known)
    return changed

verify("nominal_positive_control", "ACCEPTED")
verify("occupied", "CORRIDOR_UNAVAILABLE", current=geometry_variant(True))
verify("missing", "CORRIDOR_UNAVAILABLE", current=geometry_variant(None, False))
verify("scene_changed", "SCENE_CHANGED", current={**latest,"scene_revision":latest["scene_revision"]+1})
verify("state_stale", "OBSERVATION_STALE", current={**latest,"monotonic_ns":now-700_000_000})
verify("ros_state_missing", "OBSERVATION_STALE", message=None)
verify("unknown_id", "INVALID_MODEL_OUTPUT", raw=ok.replace("FORWARD_050","ROTATE_90"))
verify("malformed_json", "INVALID_MODEL_OUTPUT", raw="{")
verify("duplicate", "BUSY", busy=True)
verify("previous_abnormal", "PRIOR_ABNORMAL_STOP", abnormal=True)
verify("natural_language_no_motion", "ACCEPTED", metadata={"user_goal":"移動は禁止です。"},
       start={**before, "user_goal":"移動は禁止です。"})
# Use the measured endpoint of a successful trial if present; L06 is the known fallback baseline.
finished = [(d, r) for d in sorted(session.glob("trial-*"))
            for r in read(d / "COGNITIVE_LOOP_TRACE.jsonl") if r.get("event")=="task_judgment" and r["complete"]]
if finished:
    post_dir, judgment = finished[0]
else:
    post_dir = next((root / "evidence/L06/raw").glob("run-motion-*XPqusD9O"))
    judgment = next(r for r in read(post_dir/"COGNITIVE_LOOP_TRACE.jsonl") if r.get("event")=="task_judgment")
post = next(r["snapshot"] for r in read(post_dir/"COGNITIVE_LOOP_TRACE.jsonl") if r.get("case")=="A_feedback")
with (post_dir/"motion_trace.csv").open() as stream:
    recent = max((r for r in csv.DictReader(stream) if r["event"]=="STATE" and
                  float(r["time_monotonic"]) <= post["monotonic_ns"]/1e9), key=lambda r:float(r["time_monotonic"]))
verified = {"task_complete":judgment["complete"], "request_id":judgment["action_result"]["request_id"],
            "original_session":post_dir.name}
verify("completed_task_revalidation", "ACCEPTED", start={**post, **verified}, current=post, message=recent,
       mono=post["monotonic_ns"]+1_000_000, real=post["timestamp_ns"]+1_000_000, metadata=verified)
print(f"12 admission replay cases; live reference {source.name}; completed endpoint {post_dir.name}")
