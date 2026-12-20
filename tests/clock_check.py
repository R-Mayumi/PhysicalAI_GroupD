import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"sim/execution"))
from adapter import Admission
m={k:True for k in ("simulator_ready","controller_ready","observation_valid","scene_verified","corridor_clear","standing","stationary")}
m.update(session="isolated",netns="net:[1]",stop_pending=False,prior_abnormal=False,
         monotonic_ns=10_000_000_000,timestamp_ns=50_000_000_000)
def gate(now,state=m):
    return Admission(lambda:state,"isolated","net:[1]",wall=lambda:48_000_000_000,mono=lambda:now).reject()
assert gate(10_046_000_000) is None
assert gate(15_000_000_000) is None
assert gate(15_000_000_001)=="OBSERVATION_STALE"
assert gate(9_999_999_999)=="OBSERVATION_STALE"
assert gate(10_046_000_000,{**m,"session":"other"})=="READINESS_SESSION_MISMATCH"
assert gate(10_046_000_000,{**m,"observation_valid":False})=="PHYSICAL_PREREQUISITE_MISSING"
print("wall rewind, 5 s boundary, monotonic future, session mismatch, invalid source passed")
