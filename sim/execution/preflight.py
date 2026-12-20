"""Accept a non-motion request only while independent live evidence agrees."""
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import sys
import time

from adapter import Admission
from g05_config import OBSERVATION_MAX_AGE_NS, OBSERVATION_MAX_AGE_S
from gateway import write
from jsonschema import Draft202012Validator

out=Path(sys.argv[1])
session,stage=sys.argv[2:4]
net=os.readlink("/proc/self/ns/net")
contract=Path(os.environ["DFRT_B02_SCHEMA"])
schema=json.loads(contract.read_text())
schema["properties"]["session_id"]={"const":session}
schema["properties"]["freshness_limit_s"]={"const":OBSERVATION_MAX_AGE_S}
validate=Draft202012Validator(schema)

def sample(path):
    return json.loads(path.read_text())

observation_requested_ns=time.monotonic_ns()
end=time.monotonic()+2.5
while True:
    if (out/"monitor.abort").exists() or (out/"stop.request").exists():
        raise SystemExit("monitor or supervisor stopped")
    snap=sample(out/"snapshot.json")
    state=sample(out/"readiness.json")
    assert snap["netns"]==state["netns"]==net and snap["session_id"]==state["session"]==session
    validate.validate({k:v for k,v in snap.items() if k!="netns"})
    now=time.monotonic_ns()
    age=(now-snap["monotonic_ns"])/1e9
    c=snap["controllers"]
    if (snap["robot"] is not None and snap["validity"]=="valid" and 0<=age<=OBSERVATION_MAX_AGE_S
        and snap["monotonic_ns"]>=observation_requested_ns and state["monotonic_ns"]>=observation_requested_ns
        and c is not None and 0<=now-c["monotonic_ns"]<=OBSERVATION_MAX_AGE_NS):
        break
    if time.monotonic()>=end:
        raise SystemExit("fresh observer or controller data unavailable")
    time.sleep(.04)
wall=(datetime.now(timezone.utc)-datetime.fromisoformat(snap["observed_at_utc"])).total_seconds()
# UTC age is diagnostic; the fresh same-session sample uses a monotonic clock.
assert c["states"]["joint_state_broadcaster"]==c["states"]["unitree_guide_controller"]=="active"
assert Admission(lambda:state,session,net).reject() is None
assert state["origin"]=="supervised_simulator" and state["fsm"]=="fixed stand" and state["min_x_clearance_m"]>0
wait=sample(out/"initial_wait.json")
assert wait["pass_"] and wait["duration_s"]>=5 and wait["positive_inputs"]==wait["dispatches"]==0
p=snap["robot"]["position_m"]
v=snap["robot"]["velocity_mps"]
assert len(snap["robot"]["joints"])==12 and math.hypot(v["x"],v["y"])<=.01
assert max(abs(p[k]-state["pose"][k]) for k in "xyz")<=.005
write(out/f"b02-a03-{stage}.json",dict(phase=stage,session_id=session,checked_mono_ns=now,
      observation_requested_ns=observation_requested_ns,observer_age_s=age,observer_wall_age_s=wall,observation=snap,readiness=state,initial_wait=wait))
if stage=="before":
    write(out/f"{session}.queued.json",dict(skill_id="FORWARD_050",session_id=session,
          request_id=session+":fixed",profile="simulation",queued_mono_ns=time.monotonic_ns()))
