"""Summarize known values even if the frozen drive script exits before acceptance."""
import ast
import csv
from g05_config import MIN_DISTANCE_M, MAX_DISTANCE_M
import json
import math
from pathlib import Path
import re
import sys

def physical(rows):
    # Conservative diagnostic screening for obvious fallen poses, not a Rev1.0 distance/speed tolerance.
    return bool(rows) and all(float(x["z"]) >= .30 and abs(float(x["roll_deg"])) <= 20
                              and abs(float(x["pitch_deg"])) <= 20 for x in rows)

def tolerance_compatible_exit(walk, status):
    """Recognize only the unchanged driver's two distance-only policy exits."""
    if status != 1 or walk.count("Traceback (most recent call last):") != 1:
        return False
    expected = {"TARGET_REACHED": "RuntimeError: FINAL X BELOW TARGET",
                "TIME_LIMIT": "RuntimeError: TARGET NOT REACHED"}
    reason = re.search(r"^STOP_REASON = (.+)$", walk, re.M)
    if reason is None or reason[1] not in expected:
        return False
    return walk.strip().endswith(expected[reason[1]])

def summarize(run,status):
    def read(name):
        p=run/name
        return p.read_text() if p.is_file() else ""
    walk=read("walking_test.log")
    controller=read("controller.log")
    rc=read("process_cleanup.log")
    states=re.findall(r"Switched from .*? to ([^\n]+)",controller)
    reason=re.search(r"^STOP_REASON = (.+)$",walk,re.M)
    errors=re.findall(r"^(?:RuntimeError|AssertionError|TimeoutError):\s*(.+)$",walk,re.M)
    try:
        acceptance=json.loads(read("acceptance.json"))[0]
    except (ValueError,IndexError,TypeError):
        acceptance={}
    gates=dict(acceptance.get("gates",{}))
    start_xyz=re.search(r"^START_XYZ = (\([^)]+\))",walk,re.M)
    final_xyz=re.search(r"^FINAL_XYZ = (\([^)]+\))",walk,re.M)
    dx=ast.literal_eval(final_xyz[1])[0]-ast.literal_eval(start_xyz[1])[0] if start_xyz and final_xyz else None
    start=re.search(r"^START_XYZ = \(([^)]+)\)",walk,re.M)
    y=elapsed=speed=pose=fresh=stand=None
    trace_x_max=None
    trace=run/"motion_trace.csv"
    if trace.is_file():
        with trace.open() as f:
            rows=list(csv.DictReader(f))
        s=[a for a in rows if a["event"]=="STATE"]
        inputs=[a for a in rows if a["event"]=="INPUT"]
        t=lambda a:float(a["time_monotonic"])
        positive=[i for i,a in enumerate(inputs) if float(a["ly"])>0]
        if s:
            last=s[-1]
            pose={k:float(last[k]) for k in ("x","y","z","roll_deg","pitch_deg","yaw_deg")}
            if positive and positive[-1]+1 < len(inputs):
                begin=t(inputs[positive[0]])
                elapsed=t(inputs[positive[-1]+1])-begin
                back=next((t(a) for a in inputs[positive[-1]+1:] if int(a["command"])==2),None)
                window=[a for a in s if t(a)>=t(last)-1]
                motion=[a for a in s if t(a)>=begin]
                if start and motion:
                    xyz=[float(x) for x in start[1].split(",")]
                    y=max(abs(float(a["y"])-xyz[1]) for a in motion)
                    trace_x_max=max(float(a["x"])-xyz[0] for a in motion)
                gaps=[t(b)-t(a) for a,b in zip(window,window[1:])]
                if gaps:
                    fresh=max(gaps)
                if (back is not None and t(window[0]) >= back and
                    t(last)-t(window[0]) >= .95 and fresh is not None and fresh <= .6):
                    speed=max(math.hypot(float(a["vx"]),float(a["vy"])) for a in window)
                    stand=physical(window) and bool(states and states[-1]=="fixed stand")
    forward_reason=reason[1] if reason else None
    if forward_reason is None and elapsed is not None and errors:
        forward_reason=errors[-1]
    distance_only_exit=tolerance_compatible_exit(walk,status)
    if walk:
        gates["ENV-06"]=(not errors and reason is not None and reason[1]=="TARGET_REACHED" or distance_only_exit) and dx is not None and MIN_DISTANCE_M<=dx<=MAX_DISTANCE_M and y is not None and y<=.1 and elapsed is not None and elapsed<=8
        gates["ENV-07"]=stand is True and speed is not None and speed<=.01
    failed=[k for k,v in gates.items() if not v]
    final=0 if status==0 and not failed else (status or 1)
    if errors:
        failure=errors[-1]
    elif failed:
        failure="; ".join(failed)
    elif final:
        failure="OPERATOR_STOP" if (run/"stop.request").exists() else "STARTUP_OR_RUNTIME_FAILURE"
    else:
        failure=None
    return {"result":"PASS" if final==0 else "FAIL","exit_code":final,
            "forward_stop_reason":forward_reason,"final_failure_reason":failure,
            "failed_gates":failed,"gate_results":gates,"distance_x_m":dx,"trace_x_max_m":trace_x_max,
            "max_y_m":y,"forward_seconds":elapsed,"stop_max_horizontal_speed_m_s":speed,
            "last_observed_fsm":states[-1] if states else None,"physical_stand_observed":stand,
            "last_second_state_gap_s":fresh,"final_trace_pose":pose,"evidence":str(run)}

if __name__=="__main__":
    folder=Path(sys.argv[1])
    result=summarize(folder,int(sys.argv[2]))
    with (folder/"verification_summary.json").open("x") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(json.dumps(result))
    raise SystemExit(result["exit_code"])
