"""ACT_01 contract, authorization, physical admission and execution ownership."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import time
from jsonschema import Draft202012Validator, ValidationError

STANDARD = Path(os.environ["DFRT_STANDARD_ROOT"])
SCHEMA = STANDARD / "contracts/Go2_共通インターフェース.schema.json"
SKILL_PATH = STANDARD / "tools/r1_drive.py"
SCHEMA_HASH = "cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe"
SKILL_HASH = "6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1"
TARGET = {"distance_m": 0.50, "duration_s": None, "speed_mps": None}
SKILL = "FORWARD_050"
EXECUTION_SECONDS = 27
STOP_GRACE_SECONDS = 3
from g05_config import OBSERVATION_MAX_AGE_NS as AGE_NS, MIN_DISTANCE_M, MAX_DISTANCE_M
REQUEST_AGE_NS = 2_000_000_000
SESSION_SECONDS = 45
MAX_MESSAGE_BYTES = 8192

def assert_sha(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError(f"FIXED_FINGERPRINT_MISMATCH: {path}")

def unique_object(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("DUPLICATE_JSON_KEY")
    return obj

def reject_constant(value):
    raise ValueError(f"NONFINITE_JSON: {value}")

def strict_load(raw):
    if len(raw.encode("utf-8")) > MAX_MESSAGE_BYTES:
        raise ValueError("MESSAGE_TOO_LARGE")
    return json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)

def pack(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False, sort_keys=True)

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load fixed module: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

class Contract:
    def __init__(self):
        assert_sha(SCHEMA, SCHEMA_HASH)
        assert_sha(SKILL_PATH, SKILL_HASH)
        schema = json.loads(SCHEMA.read_bytes())
        Draft202012Validator.check_schema(schema)
        self.validator = {k: Draft202012Validator({**schema, "oneOf":[{"$ref":f"#/$defs/{k}"}]})
                          for k in ("ActionRequest", "ActionResult")}
        self.official = load_module("act01_original_contract", SCHEMA.with_name("Go2_契約テスト.py"))
        if self.official.SCHEMA != schema or not callable(self.official.check):
            raise RuntimeError("OFFICIAL_SEMANTIC_CHECK_UNAVAILABLE")

    def check(self, kind, obj, now_ns):
        self.validator[kind].validate(obj)
        self.official.check(kind, obj, now_ns=now_ns)

def can_correlate(obj):
    return isinstance(obj, dict) and all(isinstance(obj.get(k), str) and obj[k]
           for k in ("request_id", "frame_id")) and obj.get("profile") in ("mock", "simulation", "real")

def binding(obj):
    return (obj["profile"], obj["frame_id"], obj["action"], obj["target"], obj["timeout_s"]) == (
        "simulation", "odom", "forward_distance", TARGET, EXECUTION_SECONDS)

@dataclass(frozen=True)
class Authorization:
    session: str
    ids: frozenset
    opened: int

    @classmethod
    def load(cls, file, now):
        x = strict_load(file.read_text(encoding="utf-8"))
        if (type(x) is not dict or x.keys() != {"session","skill","request_ids"}
            or not isinstance(x["session"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", x["session"])
            or x["skill"] != SKILL or type(x["request_ids"]) is not list or not 1 <= len(x["request_ids"]) <= 32
            or not all(isinstance(i,str) and i.startswith(x["session"]+":") and len(i)<=128 for i in x["request_ids"])
            or len(set(x["request_ids"])) != len(x["request_ids"])):
            raise ValueError("INVALID_SESSION_AUTHORIZATION")
        return cls(x["session"], frozenset(x["request_ids"]), now)

    def reject(self, request, wall, mono):
        if request["request_id"] not in self.ids:
            return "REQUEST_NOT_AUTHORIZED"
        if not 0 <= mono-self.opened <= SESSION_SECONDS*1_000_000_000:
            return "SESSION_EXPIRED"
        if not 0 <= wall-request["timestamp_ns"] <= REQUEST_AGE_NS:
            return "REQUEST_STALE_OR_FUTURE"
        return None

class Admission:
    """Read only local readiness from the monitor, never from the request."""
    def __init__(self, source, session, netns, wall=time.time_ns, mono=time.monotonic_ns):
        self.source, self.session, self.netns = source, session, netns
        self.wall, self.mono = wall, mono

    def reject(self, moving=False):
        try:
            x = self.source()
            if x["session"] != self.session or x["netns"] != self.netns:
                return "READINESS_SESSION_MISMATCH"
            if x["stop_pending"] is not False:
                return "STOP_IN_PROGRESS"
            if not all(x[k] is True for k in ("simulator_ready","controller_ready","observation_valid","scene_verified","corridor_clear")):
                return "PHYSICAL_PREREQUISITE_MISSING"
            if not (type(x["monotonic_ns"]) is type(x["timestamp_ns"]) is int
                    and 0 <= self.mono()-x["monotonic_ns"] <= AGE_NS):
                return "OBSERVATION_STALE"
            if not moving and (x["standing"] is not True or x["stationary"] is not True):
                return "INITIAL_STAND_UNCONFIRMED"
            if x["prior_abnormal"] is not False:
                return "PRIOR_ABNORMAL_UNRESOLVED"
        except (OSError, ValueError, TypeError, KeyError):
            return "READINESS_UNAVAILABLE"
        return None

@dataclass(frozen=True)
class Measurement:
    origin: str
    elapsed: float = 0
    failure: str | None = None
    exit_code: int | None = None
    distance: float | None = None
    lateral: float | None = None
    forward_seconds: float | None = None
    speed: float | None = None
    standing: bool | None = None
    terminal_fresh: bool = False
    pose: dict | None = None
    physical_stop: bool | None = None
    domain_distance_only_exit: bool = False

def response(request, stamp, status, reason, measurement=None):
    m = measurement or Measurement("not_dispatched")
    return dict(schema_version="1.0", timestamp_ns=stamp, clock="system", frame_id=request["frame_id"],
                request_id=request["request_id"], profile=request["profile"], status=status, reason=reason,
                elapsed_s=m.elapsed, measured_pose=m.pose, distance_m=m.distance, stop_confirmed=m.physical_stop)

def measured_result(request, stamp, m, *, allow_fixture_success=False):
    finite = lambda x: type(x) in (int,float) and math.isfinite(x)
    verified_stop = (m.physical_stop is True and m.standing is True and m.terminal_fresh
                     and finite(m.speed) and 0 <= m.speed <= .01)
    admissible_origin = m.origin == "measured" or (allow_fixture_success and m.origin == "fixture")
    ok = (admissible_origin and not m.failure and (m.exit_code == 0 or m.domain_distance_only_exit) and verified_stop and m.pose is not None
          and all(finite(x) for x in (m.distance,m.lateral,m.forward_seconds))
          and MIN_DISTANCE_M <= m.distance <= MAX_DISTANCE_M and 0 <= m.lateral <= .10 and 0 < m.forward_seconds <= 8)
    if not ok and m.physical_stop is True and not verified_stop:
        from dataclasses import replace
        m = replace(m, physical_stop=None)
    return response(request, stamp, "SUCCEEDED" if ok else "FAILED",
                    "MEASURED_GOAL" if ok else m.failure or "MEASUREMENT_CRITERIA_NOT_MET", m)

@dataclass
class Entry:
    request: dict
    fingerprint: str
    received_ns: int
    state: str
    dispatches: int = 0
    result: dict | None = None
    reason: str | None = None

class Adapter:
    """All ledger transitions occur on the ROS executor thread."""
    def __init__(self, contract, auth, admission, execute, audit, publish, mode, wall=time.time_ns, mono=time.monotonic_ns):
        self.contract,self.auth,self.admission,self.execute = contract,auth,admission,execute
        self.audit,self.publish,self.mode,self.wall,self.mono = audit,publish,mode,wall,mono
        self.ledger = {}
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix="act01")
        self.active = None

    def record(self, key, reason, entry=None, **more):
        self.audit("request", request_id=key, reason=reason, state=entry.state if entry else None,
                   dispatches=entry.dispatches if entry else 0, **more)

    def send(self, value, *, origin, cached=False):
        self.contract.check("ActionResult",value,self.wall())
        self.publish(value, origin=origin, cached=cached)

    def finish(self, entry, value, origin):
        self.contract.check("ActionResult",value,self.wall())
        entry.state,entry.result,entry.reason = "terminal",value,value["reason"]
        self.send(value,origin=origin)
        self.record(entry.request["request_id"],value["reason"],entry)

    def receive(self, raw):
        w,t=self.wall(),self.mono()
        self.audit("request",event="received",raw=raw,received_wall_ns=w,received_mono_ns=t)
        obj=None
        try:
            obj=strict_load(raw)
            self.contract.check("ActionRequest",obj,w)
        except (ValidationError, ValueError, RecursionError) as exc:
            key=obj.get("request_id") if isinstance(obj,dict) and isinstance(obj.get("request_id"),str) else None
            self.record(key,"INVALID_CONTRACT",detail=str(exc).splitlines()[0])
            if can_correlate(obj) and key not in self.ledger:
                status="NOT_SUPPORTED" if isinstance(exc,ValueError) and str(exc)=="NOT_SUPPORTED" else "REJECTED"
                self.send(response(obj,w,status,"INVALID_CONTRACT" if status=="REJECTED" else "NOT_SUPPORTED"),
                          origin="contract_rejection")
            return
        key=obj["request_id"]
        fingerprint=hashlib.sha256(pack(obj).encode()).hexdigest()
        entry=self.ledger.get(key)
        if entry:
            if fingerprint != entry.fingerprint:
                self.record(key,"ID_CONTENT_CONFLICT",entry)
            elif entry.state=="terminal":
                self.record(key,"DUPLICATE_TERMINAL",entry)
                self.send(entry.result,origin="cached_terminal",cached=True)
            else:
                self.record(key,"DUPLICATE_IN_FLIGHT",entry)
            return
        if key in self.auth.ids:
            entry=self.ledger[key]=Entry(obj,fingerprint,t,"received")
        reason = "UNREGISTERED_BINDING" if not binding(obj) else self.auth.reject(obj,w,t)
        if reason is None:
            reason="BUSY" if self.active else self.admission.reject()
        if reason:
            result=response(obj,w,"NOT_SUPPORTED" if reason=="UNREGISTERED_BINDING" else "REJECTED",reason)
            if entry is None:
                self.record(key,reason)
                self.send(result,origin="admission_rejection")
            else:
                self.finish(entry,result,"admission_rejection")
            return
        entry.state="reserved"
        entry.dispatches+=1
        self.audit("dispatch",event="executor_reserved",request_id=key,executor=self.mode,dispatches=entry.dispatches)
        self.record(key,"AUTHORIZED_AND_ADMITTED",entry)
        self.active=(entry,self.pool.submit(self.execute,entry.received_ns))

    def poll(self):
        if self.active is None:
            return
        entry,future=self.active
        if not future.done():
            if entry.state=="reserved" and future.running():
                entry.state="running"
                self.record(entry.request["request_id"],"EXECUTOR_RUNNING",entry)
            return
        try:
            measurement=future.result()
        except Exception as exc:
            self.audit("dispatch",event="executor_exception",request_id=entry.request["request_id"],detail=str(exc))
            measurement=Measurement(self.mode,failure="EXECUTOR_ERROR")
        value=measured_result(entry.request,self.wall(),measurement)
        self.active=None
        self.finish(entry,value,measurement.origin)

    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)
        self.poll()
