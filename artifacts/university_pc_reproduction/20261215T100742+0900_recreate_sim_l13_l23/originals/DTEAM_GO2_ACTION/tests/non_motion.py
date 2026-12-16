from dataclasses import replace
import json
from pathlib import Path
import tempfile
import time

from adapter import Admission, Authorization, Contract, Measurement, measured_result
from executors import FixedExecutor

contract=Contract()
root=Path(__file__).resolve().parents[1]
req=json.loads((root/"evidence/A01/ActionRequest.example.json").read_text())
stamp=time.time_ns()
valid=Measurement("fixture",11.7,exit_code=0,distance=.51,lateral=.048,forward_seconds=4.5,speed=.002,
                  standing=True,terminal_fresh=True,pose={"x_m":.51,"y_m":.048,"yaw_rad":.001},physical_stop=True)
good=measured_result(req,stamp,valid,allow_fixture_success=True)
contract.check("ActionResult",good,stamp)
assert good["status"]=="SUCCEEDED" and good["request_id"]==req["request_id"]
print("H/I isolated builder: illustrative full metric fixture can satisfy the numerical rules offline")
assert measured_result(req,stamp,valid)["status"]=="FAILED"
for key,value in (("failure","EXECUTION_TIMEOUT"),("distance",None),("distance",.499),("distance",.531),
                  ("lateral",.101),("forward_seconds",8.1),("speed",.011),("standing",False),
                  ("pose",None),("physical_stop",None),("terminal_fresh",False),("exit_code",124)):
    result=measured_result(req,stamp,replace(valid,**{key:value}),allow_fixture_success=True)
    assert result["status"]=="FAILED",(key,value)
    contract.check("ActionResult",result,stamp)
print("I 12 blockers + fixture publication guard PASS; no success replay or publish in this test")

w,t=20000000000,10000000000
auth=Authorization("test",frozenset({"test:1"}),t)
timed={**req,"request_id":"test:1","timestamp_ns":w}
assert auth.reject(timed,w,t) is None
assert auth.reject(timed,w,t+45_000_000_001)=="SESSION_EXPIRED"
assert auth.reject(timed,w-1,t)=="REQUEST_STALE_OR_FUTURE"
print("D monotonic 45-second session and future wall-stamp rejection PASS")

base=dict(session="test",netns="net:[1]",simulator_ready=True,controller_ready=True,observation_valid=True,
          scene_verified=True,corridor_clear=True,standing=True,stationary=True,prior_abnormal=False,stop_pending=False,
          monotonic_ns=t,timestamp_ns=w)
for key,bad,why in (
 ("netns","net:[2]","READINESS_SESSION_MISMATCH"),("simulator_ready",False,"PHYSICAL_PREREQUISITE_MISSING"),
 ("controller_ready",False,"PHYSICAL_PREREQUISITE_MISSING"),("corridor_clear",False,"PHYSICAL_PREREQUISITE_MISSING"),
 ("standing",False,"INITIAL_STAND_UNCONFIRMED"),("stop_pending",True,"STOP_IN_PROGRESS"),
 ("prior_abnormal",True,"PRIOR_ABNORMAL_UNRESOLVED"),("monotonic_ns",t-600_000_001,"OBSERVATION_STALE")):
    a=Admission(lambda:{**base,key:bad},"test","net:[1]",wall=lambda:w,mono=lambda:t)
    assert a.reject()==why
assert Admission(lambda:base,"test","net:[1]",wall=lambda:w,mono=lambda:t).reject() is None
print("E eight read-only physical admission cases PASS")

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    f=p/"evaluation"; f.mkdir()
    (p/"motion_trace.csv").write_text("time_monotonic,event,x\n0.9,STATE,7\n1.1,STATE,1\n1.9,STATE,2\n2.1,STATE,99\n")
    (p/"controller.log").write_text("prior state sample\n")
    x=FixedExecutor.__new__(FixedExecutor)
    x.observations=p
    x.freeze_window(f,1.0,2.0,b"prior state sample\n")
    assert "99" not in (f/"motion_trace.csv").read_text() and "0.9" not in (f/"motion_trace.csv").read_text()
    assert x.terminal_recent(f,2.0) and not x.terminal_recent(f,2.6)
print("G10 read-only frozen window excludes pre-start and post-cutoff rows; no child spawned")
