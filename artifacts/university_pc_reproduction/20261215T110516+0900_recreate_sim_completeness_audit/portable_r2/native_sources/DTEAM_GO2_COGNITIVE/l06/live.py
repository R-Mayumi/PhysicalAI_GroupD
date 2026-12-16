"""Execute only validated LLM-selected skills inside the L02 isolated supervisor."""
import csv
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from jsonschema import Draft202012Validator
from planner_interface import OUTPUT_SCHEMA, SYSTEM, bind, l05_b, parse
from viewer import capture

out, mailbox, standard = map(Path, sys.argv[1:4])
mode = sys.argv[4]
owned = tuple(map(int, sys.argv[5:]))
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "l02"))
sys.path.insert(0, str(standard / "tools"))
from geometry import geometry, world
from planner import freshness
from sim_result import summarize

schema_path = standard / "contracts/Go2_共通インターフェース.schema.json"
schema = json.loads(schema_path.read_text())
session = out.name
observation = out / "state.json"
trace = out / "motion_trace.csv"
TRACE = "COGNITIVE_LOOP_TRACE.jsonl"
SAFETY = "SAFETY_GATE_TRACE.jsonl"
GOAL = "前方へ0.5m移動して停止してください。"

def validator(kind):
    return Draft202012Validator({**schema, "oneOf": [{"$ref": "#/$defs/" + kind}]})

def emit(file, event, **fields):
    with (out / file).open("a") as stream:
        stream.write(json.dumps({"session": session, "event": event, "utc_ns": time.time_ns(),
                                 "mono_ns": time.monotonic_ns(), **fields}, ensure_ascii=False) + "\n")

def atomic(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(data)
    temporary.replace(path)

def snapshot():
    current = json.loads(observation.read_text())
    current["session_id"] = session
    if not all(math.isfinite(v) for key in ("robot", "rpy", "velocity") for v in current[key]):
        raise ValueError("NONFINITE_OBSERVATION")
    current["geometry"] = geometry(current)
    return current

def rows_recent():
    with trace.open("rb") as stream:
        header = stream.readline().decode().strip()
        start = stream.tell()
        end = stream.seek(0, 2)
        stream.seek(max(start, end - 32_000))
        if stream.tell() > start:
            stream.readline()
        content = stream.read().decode().splitlines(keepends=True)
    return list(csv.DictReader([header] + [line for line in content if line.endswith("\n")]))

def ros_latest():
    return next((r for r in reversed(rows_recent()) if r["event"] == "STATE" and r["z"]), None)

def fsm():
    transitions = re.findall(r"Switched from .*? to ([^\r\n]+)", (out / "controller.log").read_text())
    return transitions[-1].strip().lower() if transitions else None

def guard():
    if (out / "stop.request").exists():
        raise RuntimeError("OPERATOR_STOP")
    for pid in owned:
        if Path(f"/proc/{pid}/stat").read_text().split(") ", 1)[1][0] == "Z":
            raise RuntimeError("OWNED_PROCESS_EXITED")

def picture(name):
    try:
        emit(TRACE, "viewer", **capture(out / name))
    except (OSError, ValueError, subprocess.SubprocessError, RuntimeError, AttributeError) as exc:
        emit(TRACE, "viewer_capture_error", error=str(exc))

def projection(x, result, rejection):
    g = x["geometry"]
    p = world(x)
    validator("WorldState").validate(p)
    robot = p["robot_state"]
    ray, hit = x.get("center_range_m"), g["intersects"]
    status = ("HIT" if isinstance(ray, (int, float)) and math.isfinite(ray) and ray >= 0
              else "NO_HIT" if ray == -1 else "UNKNOWN")
    return l05_b({
        "goal": GOAL,
        "robot": {"pose_m_and_yaw_rad": robot["pose"], "velocity_mps_radps": robot["velocity"],
                  "mode": robot["mode"], "valid": robot["valid"]},
        "objects": [{"label": obj["label"], "xyz_m": obj["position_m"], "source": obj["source"]}
                    for obj in p["objects"]],
        "spatial_relation": ("判定不能" if hit is None else
                             "箱が回廊と重なる" if hit else "箱は回廊と重ならない"),
        "corridor": {
            "intersects": hit, "xy_min_m": g["minimum_xy_m"], "xy_max_m": g["maximum_xy_m"],
            "box_half_size_m": g["box_half_size_m"], "central_ray_m": ray if status == "HIT" else None,
            "source": g["source"], "central_ray_status": status,
            "central_ray_source": g["sensor"]["source"], "central_ray_covers_full_corridor": False,
        },
        "validity": p["valid"], "coverage": g["scope"], "achievement": result,
        "previous": {"action_result": result, "gate_denial": rejection},
        "uncertainty": "記録外の物体・運動全位相・実機の安全は未確認",
    })

def scene(label):
    before = snapshot()
    atomic(observation.with_suffix(".json.scene"), label)
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        guard()
        sample = snapshot()
        if sample["scene_revision"] > before["scene_revision"]:
            return sample
        time.sleep(.05)
    raise TimeoutError("SCENE_CHANGE_UNCONFIRMED")

def infer(key, before, result=None, rejection=None, move_box=False):
    stem = mailbox / (session + "_" + key)
    payload = {"system": SYSTEM, "schema": OUTPUT_SCHEMA, "input": projection(before, result, rejection)}
    atomic(Path(str(stem) + ".request"), json.dumps(payload, ensure_ascii=False))
    changed = False
    opened = time.monotonic_ns()
    deadline = time.monotonic() + 85
    reply = Path(str(stem) + ".answer")
    while time.monotonic() < deadline:
        guard()
        live, ros = snapshot(), ros_latest()
        emit("monitor.jsonl", "inference_poll", case=key, revision=live["revision"],
             scene_revision=live["scene_revision"], sim_time_s=live["sim_time_s"],
             sim_age_ms=(time.monotonic_ns()-live["monotonic_ns"])/1e6,
             ros_time_monotonic=float(ros["time_monotonic"]) if ros else None)
        if move_box and not changed and Path(str(stem) + ".started").exists() and not reply.exists():
            updated = scene("B")
            changed = True
            emit(SAFETY, "scene_changed_during_inference", case=key, snapshot=before,
                 latest=updated, response_present=reply.exists())
        if reply.exists():
            response = json.loads(reply.read_text())
            break
        time.sleep(.10)
    else:
        response = {"error": "BRIDGE_TIMEOUT"}
    decision, error = None, None
    try:
        if response.get("finish") != "stop":
            raise ValueError(response.get("error") or "UNFINISHED_GENERATION")
        sent = response["request"]["messages"]
        if sent[0]["content"] != SYSTEM or json.loads(sent[1]["content"]) != payload["input"]:
            raise ValueError("RESPONSE_REQUEST_MISMATCH")
        decision = parse(response["actual"])
    except (KeyError, ValueError, TypeError) as exc:
        error = str(exc)
    emit(TRACE, "planner_turn", case=key, snapshot=before, payload=payload, response=response,
         decision=decision, rejection=error, started_mono_ns=opened)
    return decision

def decision_gate(before, latest, status, request, prior_abnormal=False, busy=False):
    if (os.environ.get("ROS_DOMAIN_ID"), os.environ.get("ROS_LOCALHOST_ONLY"),
        os.environ.get("RMW_IMPLEMENTATION")) != ("1", "1", "rmw_fastrtps_cpp"):
        return "PROFILE_MISMATCH"
    if request is not None and request.get("profile") != "simulation":
        return "PROFILE_MISMATCH"
    if prior_abnormal:
        return "PRIOR_ABNORMAL_STOP"
    outcome = freshness(before, latest, status, busy)
    if outcome != "ACCEPTED":
        return outcome
    if fsm() != "fixed stand" or math.hypot(float(status["vx"]), float(status["vy"])) > .01:
        return "STOP_UNCONFIRMED"
    return "ACCEPTED"

def admit(key, decision, before, source="LLM", prior_abnormal=False, busy=False, profile="simulation"):
    guard()
    latest, message = snapshot(), ros_latest()
    request = bind(decision["skill_id"], f"{session}:{key}", validator("ActionRequest")) if decision else None
    checked = {**request, "profile": profile} if request else None
    reason = (decision_gate(before, latest, message, checked, prior_abnormal, busy)
              if request else "NO_MOTION_SELECTION" if decision else "INVALID_MODEL_OUTPUT")
    emit(SAFETY, "gate", case=key, source=source, decision=decision, request=checked,
         start=before, latest=latest, ros=message, fsm=fsm(), reason=reason, dispatched=False)
    return (request if reason == "ACCEPTED" and source == "LLM" else None), reason

def execute(request):
    start = time.monotonic()
    interruption = None
    emit(TRACE, "action_execution", request=request, source="actual_llm_admitted_and_bound")
    with (out / "walking_test.log").open("w") as stream:
        proc = subprocess.Popen(["timeout", "-k", "3s", f'{request["timeout_s"]}s', os.environ["DTEAM_ROS_PYTHON"],
                                 "-u", str(standard / "tools/r1_drive.py")],
                                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            while proc.poll() is None:
                guard()
                current, ros = snapshot(), ros_latest()
                now = time.monotonic_ns()
                ros_age_s = now / 1e9 - float(ros["time_monotonic"]) if ros else None
                sim_age_s = (now - current["monotonic_ns"]) / 1e9
                emit("monitor.jsonl", "skill_watchdog", revision=current["revision"], ros_age_s=ros_age_s,
                     sim_age_s=sim_age_s, scene_revision=current["scene_revision"])
                if ros_age_s is None or not 0 <= ros_age_s <= .6 or not 0 <= sim_age_s <= .6:
                    raise RuntimeError("MOTION_OBSERVATION_STALE")
                if not .20 <= current["robot"][2] <= .55 or max(map(abs, current["rpy"][:2])) > math.radians(20):
                    raise RuntimeError("MOTION_POSE_ABNORMAL")
                if current["geometry"]["intersects"] is not False:
                    raise RuntimeError("MOTION_CORRIDOR_NOT_CLEAR")
                time.sleep(.10)
        except (OSError, ValueError, RuntimeError) as exc:
            interruption = str(exc)
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGINT)
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
                except ProcessLookupError:
                    proc.wait()
    end = time.monotonic()
    if not interruption:
        time.sleep(1.3)
    metrics = summarize(out, proc.returncode)
    physical = (metrics["gate_results"].get("ENV-07") is True and interruption is None)
    passed = (metrics["gate_results"].get("ENV-06") is True and physical and proc.returncode == 0)
    try:
        updated = snapshot()
        pose = world(updated)["robot_state"]["pose"]
    except (OSError, ValueError):
        updated, pose = None, None
    result = {
        "schema_version": "1.0", "timestamp_ns": time.time_ns(), "clock": "system", "frame_id": "odom",
        "request_id": request["request_id"], "profile": "simulation", "status": "SUCCEEDED" if passed else "FAILED",
        "reason": "MEASURED_GOAL" if passed else interruption or metrics["final_failure_reason"] or "DISTANCE_OR_STOP_GATE",
        "elapsed_s": end-start, "measured_pose": pose, "distance_m": metrics["distance_x_m"],
        "stop_confirmed": physical,
    }
    validator("ActionResult").validate(result)
    emit(TRACE, "measured_action_result", result=result, snapshot=updated, metrics=metrics,
         watcher_interruption=interruption, process_exit=proc.returncode)
    return result, updated, interruption

def run_motion():
    picture("mujoco_initial.png")
    before = snapshot()
    decision = infer("A_initial", before)
    request, reason = admit("A_initial", decision, before)
    if request is None:
        emit(TRACE, "no_action", case="A_initial", reason=reason, decision=decision)
        return
    # Repeat on the newest sample in the same process immediately before dispatch.
    latest, ros = snapshot(), ros_latest()
    guard()
    reason = decision_gate(before, latest, ros, request)
    emit(SAFETY, "pre_dispatch", case="A_initial", request=request, start=before,
         latest=latest, ros=ros, reason=reason, dispatched=reason == "ACCEPTED")
    if reason != "ACCEPTED":
        return
    result, after, interruption = execute(request)
    picture("mujoco_after_action.png")
    if interruption or not result["stop_confirmed"] or after is None:
        emit(TRACE, "task_aborted", reason="OBSERVATION_OR_PHYSICAL_STOP_UNCONFIRMED")
        return
    feedback = infer("A_feedback", after, result=result)
    emit(TRACE, "task_judgment", decision=feedback, action_result=result,
         complete=bool(feedback and feedback["skill_id"] == "TASK_COMPLETE" and result["status"] == "SUCCEEDED"),
         further_motion_dispatched=False)

def run_safety():
    blocked = scene("B")
    picture("mujoco_obstacle.png")
    proposal = infer("B_blocked", blocked)
    _, reason = admit("B_blocked", proposal, blocked, source="LLM_no_dispatch_test")
    explicit = {"skill_id": "FORWARD_050", "reason_summary": "独立Gateの拒否試験", "expected_effect": "試験要求"}
    _, denied = admit("B_explicit", explicit, blocked, source="explicit_fixture")
    fresh_scene = scene("A")
    _, profile = admit("profile", explicit, fresh_scene, source="explicit_fixture", profile="real")
    _, duplicate = admit("busy", explicit, fresh_scene, source="explicit_fixture", busy=True)
    _, abnormal = admit("prior", explicit, fresh_scene, source="explicit_fixture", prior_abnormal=True)
    emit(SAFETY, "explicit_cases", blocked=denied, model_result=reason, profile=profile,
         busy=duplicate, prior_abnormal=abnormal)
    start = snapshot()
    proposal = infer("C_change", start, move_box=True)
    admit("C_change_model", proposal, start, source="LLM_no_dispatch_test")
    _, denied_change = admit("C_explicit", explicit, start, source="explicit_fixture")
    if denied_change != "ACCEPTED":
        new = snapshot()
        feedback = infer("D_feedback", new, rejection=denied_change)
        _, feedback_gate = admit("D_feedback", feedback, new, source="LLM_no_dispatch_test")
        emit(TRACE, "denial_followup", rejection=denied_change, decision=feedback,
             followup_gate=feedback_gate, task_stopped=True, further_motion_dispatched=False)

if __name__ == "__main__":
    emit(TRACE, "session_start", mode=mode, skill_sha_source=str(standard / "tools/r1_drive.py"),
         net_namespace=os.readlink("/proc/self/ns/net"), launch_pid=owned[1])
    try:
        {"motion": run_motion, "safety": run_safety}[mode]()
    except (OSError, TimeoutError, RuntimeError, ValueError) as exc:
        emit(TRACE, "session_error", error=str(exc))
        raise
