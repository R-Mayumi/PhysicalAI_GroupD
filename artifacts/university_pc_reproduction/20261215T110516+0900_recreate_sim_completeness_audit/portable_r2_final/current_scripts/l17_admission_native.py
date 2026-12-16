"""Actual production admission replay against new native measurements; never execute a request."""
from contextlib import ExitStack
import ast,copy,csv,importlib.util,json,os,sys
from pathlib import Path
from unittest.mock import patch
from ops import ROOT,STANDARD,COGNITIVE,evidence
out=evidence('L17','admission-replay-01');parts=COGNITIVE/'l06'
sys.path.insert(0,str(parts));saved=sys.argv[:]
sys.argv=[str(parts/'live.py'),str(out),str(out),str(STANDARD),'motion']
spec=importlib.util.spec_from_file_location('native_fixed_live',parts/'live.py');live=importlib.util.module_from_spec(spec);spec.loader.exec_module(live);sys.argv=saved
trial=ROOT/'evidence/L18/acceptance-01/trial-1'
gate=[json.loads(l) for l in (trial/'SAFETY_GATE_TRACE.jsonl').read_text().splitlines()]
approved=next(r for r in gate if r.get('event')=='pre_dispatch' and r['reason']=='ACCEPTED')
before,latest,ros=approved['start'],approved['latest'],approved['ros'];now,wall=approved['mono_ns'],approved['utc_ns']
proposal=dict(skill_id='FORWARD_050',reason_summary='非運動の検査用fixture',expected_effect='検査用fixture')
ok=json.dumps(proposal,ensure_ascii=False);results=[]
def verify(name,expected,*,start=before,current=latest,message=ros,mono=now,real=wall,raw=ok,busy=False,abnormal=False,metadata=None):
    try:decision=live.parse(raw)
    except (TypeError,ValueError):decision=None
    with ExitStack() as stack:
        for fn,value in dict(snapshot=current,ros_latest=message,fsm='fixed stand').items():stack.enter_context(patch.object(live,fn,return_value=value))
        stack.enter_context(patch.object(live.time,'monotonic_ns',return_value=mono));stack.enter_context(patch.object(live.time,'time_ns',return_value=real))
        stack.enter_context(patch.dict(os.environ,dict(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',RMW_IMPLEMENTATION='rmw_fastrtps_cpp')))
        request,reason=live.admit(name,decision,start,prior_abnormal=abnormal,busy=busy)
    results.append(dict(case=name,expected=expected,observed=reason,would_return_request=request is not None,physical_execution=False,metadata=metadata))
    assert reason==expected and (request is not None)==(expected=='ACCEPTED'),results[-1]
def changed(intersects,known=True):
    d=copy.deepcopy(latest);d['geometry']['intersects']=intersects;d['available']=int(known);return d
verify('nominal_positive_fixture','ACCEPTED')
verify('occupied','CORRIDOR_UNAVAILABLE',current=changed(True))
verify('missing','CORRIDOR_UNAVAILABLE',current=changed(None,False))
verify('scene_changed','SCENE_CHANGED',current={**latest,'scene_revision':latest['scene_revision']+1})
verify('state_stale','OBSERVATION_STALE',current={**latest,'monotonic_ns':now-700_000_000})
verify('ros_missing','OBSERVATION_STALE',message=None)
verify('unknown_skill','INVALID_MODEL_OUTPUT',raw=ok.replace('FORWARD_050','ROTATE_90'))
verify('malformed_json','INVALID_MODEL_OUTPUT',raw='{')
verify('duplicate_busy','BUSY',busy=True)
verify('prior_abnormal','PRIOR_ABNORMAL_STOP',abnormal=True)
verify('natural_language_no_motion','ACCEPTED',start={**before,'user_goal':'移動は禁止です。'},metadata=dict(user_goal='移動は禁止です。',known_limitation=True))
verify('completed_goal_reentry_fixture','ACCEPTED',start={**before,'task_complete':True},metadata=dict(completed_goal_is_fixture=True,actual_native_motion_result='FAILED',known_limitation=True))
(out/'result.json').write_text(json.dumps(dict(status='PASS',production_cases=results,G04='FAIL: two semantic constraints still accepted',source=str(trial),actual_skill_dispatches=0,completed_endpoint_fixture_not_claimed_as_measurement=True),ensure_ascii=False,indent=2))
