"""Bind a validated formal transition to the unchanged G05 motion gateway."""
import json
from pathlib import Path
import sys
import time
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from formal import Formula,progress,accepting,route
from translate import cases_equivalent,explicit_move,query,VOCAB

def load(path):return json.loads(path.read_text())
def save(path,data):
 temp=path.with_suffix(".tmp");temp.write_text(json.dumps(data,ensure_ascii=False,indent=2));temp.replace(path)
def prepare(out,text):
 trace=dict(task_id=uuid4().hex,original=text,goals=["at_goal"],order=[],forbidden=["collide"],
            allowed_skills=["FORWARD_050"],end_conditions=["observed_goal","measured_stop","fixed_stand"],
            revision=None,justification="G06 independent fixed-skill contract")
 target=out/"formal.json"
 save(target,trace)
 is_move=explicit_move(text)
 if is_move and (out/"formal-consumed.json").exists():
  consumed=load(out/"formal-consumed.json")
  trace.update(status="COMPLETE",reason="ALREADY_COMPLETED",completed_task_id=consumed["task_id"],
               accepted=True,revision=consumed["revision"],formula=consumed["formula"])
  save(target,trace)
  return None
 try:
  value=query(text,out/"formal-model.json",physical=is_move)
  if value is not None:
   Formula(value,VOCAB)
 except (ValueError,RuntimeError,OSError,KeyError) as e:
  trace.update(status="REJECTED",reason="INVALID_DIRECT_FORMULA",error=str(e));save(target,trace);return None
 trace.update(translation="direct_ltlf",formula=value)
 if not is_move:
  trace.update(status="REJECTED",reason="UNSUPPORTED_OR_CANCELLED");save(target,trace);return None
 matches,witness=cases_equivalent(value,"F at_goal & G !collide")
 if not matches:
  trace.update(status="REJECTED",reason="SEMANTIC_MISMATCH",counterexample=witness);save(target,trace);return None
 try:
  snap=load(out/"snapshot.json")
  reading=load(out/"readiness.json")
  age=(time.monotonic_ns()-snap["monotonic_ns"])/1e9
  monitor_age=(time.monotonic_ns()-reading["monotonic_ns"])/1e9
  if (snap["session_id"]!=out.name or reading["session"]!=out.name or snap["netns"]!=reading["netns"]
      or snap["validity"]!="valid" or not 0<=age<=5 or not 0<=monitor_age<=5):
   raise ValueError("STATE_INVALID")
  if not all(reading[k] is True for k in ("scene_verified","corridor_clear","observation_valid","standing","stationary")):
   raise ValueError("PHYSICAL_PREREQUISITE_MISSING")
 except (OSError,ValueError,KeyError,TypeError) as e:
  trace.update(status="REJECTED",reason=str(e));save(target,trace);return None
 f=Formula(value,VOCAB); residual=progress(f.initial,set())
 path=route("start",residual,lambda place:[("FORWARD_050","goal")] if place=="start" else [],
            lambda place:{"at_goal","moved"} if place=="goal" else set())
 if path!=[("FORWARD_050","goal")]:
  trace.update(status="REJECTED",reason="NO_SUPPORTED_TRANSITION");save(target,trace);return None
 trace.update(status="AUTHORIZED",reason="FORMAL_TRANSITION_ENABLED",revision=snap["sample_id"],
              session=out.name,map_revision="g06-g05-rev03-fixed-scene",origin=snap["robot"]["position_m"],
              observation_age_s=age,plan=path,dfa_residual=repr(residual))
 save(target,trace)
 return "forward_050"

def finish(out,result):
 try:state=load(out/"formal.json")
 except OSError:return
 if state.get("status")!="AUTHORIZED":return
 try:
  post=load(out/"b02-a03-after.json")["observation"]
  pre=load(out/"b02-a03-before.json")["observation"]
  dx=post["robot"]["position_m"]["x"]-pre["robot"]["position_m"]["x"]
  observed=(pre["session_id"]==post["session_id"]==out.name and result.get("request_id")==out.name+":fixed"
   and post["validity"]=="valid" and 0<post["monotonic_ns"]-pre["monotonic_ns"]
   and 0<=(time.monotonic_ns()-post["monotonic_ns"])/1e9<=5
   and result.get("status")=="SUCCEEDED" and result.get("stop_confirmed") is True and .40<=dx<=.60)
 except (OSError,KeyError,ValueError,TypeError):
  observed=False;dx=None
 labels={"at_goal","moved"} if observed else set()
 f=Formula(state["formula"],VOCAB); done=observed and f.truth([set(),labels])
 state.update(status="COMPLETE" if done else "FAILED",measured_delta_x_m=dx,
              accepted=done,actual_labels=sorted(labels),result=result)
 save(out/"formal.json",state)
 if done:
  save(out/"formal-consumed.json",state)
 return state
