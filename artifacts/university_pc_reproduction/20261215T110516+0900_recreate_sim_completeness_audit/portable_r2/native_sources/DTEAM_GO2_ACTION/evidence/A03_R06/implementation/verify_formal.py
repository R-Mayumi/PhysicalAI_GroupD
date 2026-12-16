"""Independent evidence evaluation after each namespace is recovered."""
import ast
import csv
import json
import math
from pathlib import Path
import re
import sys

from adapter import Contract, SKILL_PATH, binding, load_module, strict_load

out = Path(sys.argv[1])
std = Path.home()/"DTEAM_GO2_STANDARD"
assert out.parent.resolve() == Path.home()/"DTEAM_GO2_ACTION/evidence/A03_R06/formal"
assert out.resolve() == out

def text(name):
    file=out/name
    return file.read_text(errors="replace") if file.exists() else ""

def one(name):
    return json.loads(text(name)) if text(name) else None

def jsonl(name):
    return [json.loads(x) for x in text(name).splitlines() if x]

def csv_rows(name):
    return list(csv.DictReader(text(name).splitlines()))

def equal(a,b):
    return a is not None and b is not None and math.isclose(a,b,abs_tol=1e-6,rel_tol=0)

def time_of(row):
    return float(row["time_monotonic"])

def physical(row):
    return float(row["z"])>=.30 and abs(float(row["roll_deg"]))<=20 and abs(float(row["pitch_deg"]))<=20

gates={f"G{i:02}":"BLOCKED" for i in range(2,13) if i!=11}
details={}
def grade(key,value):
    gates[key]="PASS" if value else "FAIL"

namespace=text("namespace.log")
net=re.search(r"^outer=net:\[(\d+)\]\ninner=net:\[(\d+)\]",namespace)
pid=re.search(r"^outer_pid=pid:\[(\d+)\]\ninner_pid=pid:\[(\d+)\]",namespace,re.M)
isolated=bool(net and pid and net[1]!=net[2] and pid[1]!=pid[2] and "/8 ::1/128" in namespace
              and text("profile.log").strip()=="rmw_fastrtps_cpp 1 1 builtin-localhost")
controllers=text("controllers.exit").strip()=="0" and (out/"sockets_before_motion.txt").is_file()
grade("G02",isolated and controllers and "network_interface: lo, domain: 1" in text("controller.log")
      and "12 joints with finite state" in text("session.log"))
wait=one("initial_wait.json")
sent=one("client_request.json")
request_log=jsonl("ACTION_REQUEST_TRACE.jsonl")
received=[x for x in request_log if x.get("event")=="received"]
dispatch=jsonl("DISPATCH_TRACE.jsonl")
starts=[x for x in dispatch if x["event"]=="fixed_child_started"]
windows=[x for x in dispatch if x["event"]=="measurement_window"]
monitor=jsonl("readiness_trace.jsonl")
states=csv_rows("motion_trace.csv")
measure=None
request=None
terminal=None
details["dispatch_count"]=len(starts)
details["initial_wait"]=wait
details["monitor_abort"]=text("monitor.abort").strip() or None
details["outer_rc"]=int(text("outer.exit")) if text("outer.exit") else None
if wait:
    details["initial_observed_state"]=min(
        (m for m in monitor if m["monotonic_ns"]/1e9>=wait["first_mono_s"]-.001),
        key=lambda m:m["monotonic_ns"],default=None)
    before_send=[r for r in states if r["event"]=="INPUT" and (not sent or time_of(r)<sent["send_mono_ns"]/1e9)]
    before_send_start=[r for r in starts if not sent or r["logged_mono_ns"]<sent["send_mono_ns"]]
    initial_ok=(wait["pass_"] and wait["duration_s"]>=5 and wait["max_state_gap_s"]<=.6 and wait["xy_drift_m"]<=.005
                and wait["z_range_m"]<=.005 and wait["speed_max_m_s"]<=.01 and wait["positive_inputs"]==0
                and wait["dispatches"]==0 and not before_send_start and not any(float(r["ly"])>0 for r in before_send))
    grade("G03",initial_ok)
if details["monitor_abort"]=="MOVEMENT_CORRIDOR_UNVERIFIED" and not starts:
    details["blocked_reason"]="MOVEMENT_CORRIDOR_UNVERIFIED"
if sent and received:
    contract=Contract()
    request=strict_load(sent["raw"])
    details["request"]=request
    contract_ok=True
    try:
        contract.check("ActionRequest",request,received[0]["received_wall_ns"])
    except Exception as exc:
        contract_ok=False
        details["request_contract_failure"]=str(exc)
    grade("G04",len(received)==1 and sent["raw"].encode()==received[0]["raw"].encode()
          and request==sent["payload"] and binding(request) and contract_ok
          and request["request_id"]==out.name+":fixed" and received[0]["received_mono_ns"]>=sent["send_mono_ns"])
    admission=[x for x in request_log if x.get("reason")=="AUTHORIZED_AND_ADMITTED"]
    before=[m for m in monitor if m["observed_mono_ns"]<=received[0]["received_mono_ns"]]
    ready=before[-1] if before else None
    details["last_readiness_before_request"]=ready
    age=(received[0]["received_mono_ns"]-ready["monotonic_ns"])/1e9 if ready else None
    grade("G05",len(admission)==1 and ready is not None and 0<=age<=.6 and ready["session"]==out.name
          and ready["standing"] and ready["stationary"] and ready["observation_valid"] and ready["corridor_clear"]
          and ready["min_x_clearance_m"]>0 and not ready["prior_abnormal"]
          and 0<=received[0]["received_wall_ns"]-request["timestamp_ns"]<=2_000_000_000)
    dispatched_ok=(len(starts)==1 and starts[0]["argv"]==["/usr/bin/python3","-u",str(SKILL_PATH)]
                   and starts[0]["logged_mono_ns"]>=received[0]["received_mono_ns"])
    grade("G06",dispatched_ok)
if windows:
    window=windows[0]
    m=window["measurement"]
    frozen=csv_rows("evaluation/motion_trace.csv")
    inputs=[x for x in frozen if x["event"]=="INPUT"]
    samples=[x for x in frozen if x["event"]=="STATE"]
    positive=[i for i,x in enumerate(inputs) if float(x["ly"])>0]
    walk=text("evaluation/walking_test.log")
    fsm=re.findall(r"Switched from .*? to ([^\r\n]+)",text("evaluation/controller.log"))
    def xyz(key):
        match=re.search(r"^"+key+r" = (\([^)]+\))",walk,re.M)
        return ast.literal_eval(match[1]) if match else None
    start,final=xyz("START_XYZ"),xyz("FINAL_XYZ")
    distance=round(final[0]-start[0],6) if start and final else None
    lateral=duration=speed=gap=age=span=None
    stop=physical_stand=False
    terminal_pose=None
    if samples:
        age=window["cutoff_mono_s"]-time_of(samples[-1])
        final_s=[x for x in samples if time_of(x)>=time_of(samples[-1])-1]
        span=time_of(final_s[-1])-time_of(final_s[0])
        terminal_pose=dict(x_m=float(samples[-1]["x"]),y_m=float(samples[-1]["y"]),
                           yaw_rad=math.radians(float(samples[-1]["yaw_deg"])))
        gap=max((time_of(y)-time_of(x) for x,y in zip(final_s,final_s[1:])),default=None)
        if positive and positive[-1]+1<len(inputs):
            first=time_of(inputs[positive[0]])
            neutral=time_of(inputs[positive[-1]+1])
            duration=neutral-first
            moving_states=[x for x in samples if time_of(x)>=first]
            if start and moving_states:
                lateral=max(abs(float(x["y"])-start[1]) for x in moving_states)
            stand_request=next((time_of(x) for x in inputs[positive[-1]+1:] if int(x["command"])==2),None)
            if stand_request is not None and stand_request<=time_of(final_s[0]) and span>=.95 and gap is not None and gap<=.6:
                speed=max(math.hypot(float(x["vx"]),float(x["vy"])) for x in final_s)
                physical_stand=bool(fsm and fsm[-1]=="fixed stand" and all(physical(x) for x in final_s))
                stop=physical_stand and speed<=.01 and 0<=age<=.6
    measure=dict(start_xyz_m=start,final_xyz_m=final,terminal_pose=terminal_pose,x_m=distance,max_y_m=lateral,
                 positive_s=duration,terminal_speed_m_s=speed,terminal_span_s=span,terminal_state_age_s=age,
                 terminal_max_gap_s=gap,physical_stand=physical_stand,stop_confirmed=stop,
                 final_fsm=fsm[-1] if fsm else None,child=m,measurement_window=window)
    details["measurement"]=measure
    grade("G07",distance is not None and .5<=distance<=.53 and lateral is not None and lateral<=.10
          and duration is not None and 0<duration<=8 and equal(distance,m["distance"]) and equal(lateral,m["lateral"])
          and equal(duration,m["forward_seconds"]))
    grade("G08",stop and m["physical_stop"] is True and m["terminal_fresh"] and equal(speed,m["speed"]))
published=jsonl("ACTION_RESULT_TRACE.jsonl")
client=jsonl("client_results.jsonl")
if published:
    terminal=published[-1]["payload"]
    details["action_result"]=terminal
    contract_ok=True
    try:
        Contract().check("ActionResult",strict_load(published[-1]["raw"]),published[-1]["payload"]["timestamp_ns"])
    except Exception as exc:
        contract_ok=False
        details["result_contract_failure"]=str(exc)
    grade("G09",len(published)==1 and contract_ok and measure is not None and terminal["status"]=="SUCCEEDED"
          and terminal["reason"]=="MEASURED_GOAL" and terminal["stop_confirmed"] is True
          and terminal["measured_pose"]==measure["terminal_pose"] and equal(terminal["distance_m"],measure["x_m"])
          and gates["G07"]==gates["G08"]=="PASS")
if client and published and request:
    grade("G10",len(client)==len(published)==1 and request["request_id"]==terminal["request_id"]==client[0]["payload"]["request_id"]
          and published[0]["raw"].encode()==client[0]["raw"].encode()
          )
capture=None
if (out/"dds.pcap").is_file():
    try:
        capture=load_module("fixed_capture",std/"tools/sim_acceptance.py").capture(out/"dds.pcap")
    except (OSError,TypeError,ValueError,AssertionError) as exc:
        details["capture_error"]=repr(exc)
remaining=text("remaining_processes.log").splitlines()[1:]
scope_clean=(len(remaining)==2 and remaining[0].split()[:2]==["1","0"] and remaining[1].split()[1:3]==["1","ps"])
checks12=dict(
    G12a=isolated and capture is not None and capture["rtps"]>0 and capture["non_loopback"]==[] and capture["drops"]==0,
    G12b=text("cleanup.exit").strip()=="0" and "RECORDER COOPERATIVE STOP" in text("trace.log")
         and "forced=1" not in text("process_cleanup.log"),
    G12c=(out/"remaining_udp.log").is_file() and not text("remaining_udp.log")
         and (out/"host_trial_residual.log").is_file() and not text("host_trial_residual.log") and scope_clean,
    G12d=(out.parent.parent/"IMPLEMENTATION_FREEZE.sha256").is_file()
         and (out.parent.parent/"fingerprints.pre.sha256").is_file())
details["g12_checks"]=checks12
grade("G12",all(checks12.values()))
details["pcap"]=capture
result="PASS" if all(v=="PASS" for v in gates.values()) and details["outer_rc"]==0 and not details["monitor_abort"] else (
    "BLOCKED" if details.get("blocked_reason") else "FAIL")
with (out/"verification.json").open("x") as f:
    json.dump(dict(result=result,gates=gates,**details),f,indent=2,allow_nan=False)
print(json.dumps(dict(result=result,gates=gates,dispatch_count=len(starts))))
raise SystemExit(0 if result=="PASS" else 1)
