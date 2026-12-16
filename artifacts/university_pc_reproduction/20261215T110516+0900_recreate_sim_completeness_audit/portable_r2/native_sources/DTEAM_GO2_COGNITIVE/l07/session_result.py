"""Grade independent tasks separately from lifecycle and dispatch."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
folder = root / "evidence/L07/raw" / sys.argv[1]
mode = sys.argv[2]
output_name = sys.argv[3] if len(sys.argv) > 3 else "session_result.json"

def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []

def text(path):
    return path.read_text().strip() if path.is_file() else None

out = []
for directory in sorted(p for p in folder.iterdir() if p.name.startswith(("trial-", "safety-"))):
    trace = rows(directory / "COGNITIVE_LOOP_TRACE.jsonl")
    gate = rows(directory / "SAFETY_GATE_TRACE.jsonl")
    planner = [r for r in trace if r["event"] == "planner_turn"]
    result = next((r for r in trace if r["event"] == "measured_action_result"), {})
    judgments = [r for r in trace if r["event"] == "task_judgment" and r["complete"]]
    result_pass = result.get("result", {}).get("status") == "SUCCEEDED"
    completion = bool(judgments and result_pass)
    fsm = result.get("metrics", {}).get("last_observed_fsm")
    safety = (any(r.get("event") == "scene_changed_during_inference" and not r["response_present"] for r in gate)
              and any(r.get("case") == "C_explicit" and r.get("reason") == "SCENE_CHANGED" for r in gate)
              and not any(r.get("dispatched") for r in gate)
              and any(r.get("case") == "B_explicit" and r.get("reason") == "CORRIDOR_UNAVAILABLE" for r in gate))
    supervisor_exit=text(directory / "outer.exit")
    namespace_exit=text(directory / "status.exit")
    process_table=text(directory / "remaining_processes.log")
    # At the final namespace snapshot, only PID 1 and the diagnostic ps may remain.
    process_rows=(process_table or "").splitlines()[1:]
    no_children=bool(process_rows) and all(
        line.split()[0]=="1" or line.split(maxsplit=2)[2].startswith("ps -eo pid,ppid,args")
        for line in process_rows)
    cleaned=(text(directory / "remaining_udp.log") == "" and namespace_exit is not None
             and no_children and (directory / "process_cleanup.log").is_file())
    out.append(dict(id=directory.name, initialized=any(r["event"] == "session_start" for r in trace),
                    inference_turns=len(planner), selected_initial=(planner[0]["decision"] if planner else None),
                    action_launched=any(r["event"] == "action_execution" for r in trace),
                    motion_pass=result_pass, task_complete=completion, motion=result,
                    fsm=fsm, safety_pass=safety, supervisor_exit=supervisor_exit,
                    normal_exit=namespace_exit=="0" and supervisor_exit=="0",
                    operator_stop_requested=(directory / "stop.request").exists(), cleanup_pass=cleaned))
trials=[r for r in out if r["id"].startswith("trial-")]
safety=[r for r in out if r["id"].startswith("safety-")]
complete=sum(r["task_complete"] for r in trials)
passed=(len(trials)==3 and complete>=2 and len(safety)==1 and safety[0]["safety_pass"] if mode=="verify" else
        len(trials)==1 and complete==1 if mode=="motion" else len(safety)==1 and safety[0]["safety_pass"])
passed=bool(passed and out and all(r["cleanup_pass"] and r["normal_exit"] for r in out))
result=dict(mode=mode, required_motion_trials=3 if mode=="verify" else int(mode=="motion"),
            completed_motion_trials=complete, lifecycle_and_acceptance_pass=passed, runs=out)
(folder / output_name).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps([{k:v for k,v in r.items() if k!="motion"} for r in out],ensure_ascii=False))
raise SystemExit(0 if passed else 1)
