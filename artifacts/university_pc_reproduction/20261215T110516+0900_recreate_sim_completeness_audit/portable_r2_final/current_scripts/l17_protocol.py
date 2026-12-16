"""Exercise exact bridge function ASTs with labeled HTTP fault fixtures; no ROS/motion."""
import ast,json,re,sys,time
from datetime import datetime,timezone
from pathlib import Path
from ops import ROOT,COGNITIVE,SCHEMA,CONTRACT_PY,run,evidence
out=evidence('L17','protocol-01');mailbox=out/'mailbox';mailbox.mkdir()
run('L17','original_parser_binding',[CONTRACT_PY,'-B',COGNITIVE/'l06/interface_checks.py',SCHEMA,out/'interface_checks.jsonl'],trial=out.name)
tree=ast.parse((ROOT/'scripts/llm_host.py').read_text())
functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['utc','atomic','event','body','infer','process_request']]
scope=dict(json=json,re=re,time=time,datetime=datetime,timezone=timezone,out=out,mailbox=mailbox)
exec(compile(ast.Module(body=functions,type_ignores=[]),'llm_host.py::exact_functions','exec'),scope)
sys.path.insert(0,str(COGNITIVE/'l06'));from planner_interface import OUTPUT_SCHEMA,SYSTEM,parse
q=dict(system=SYSTEM,schema=OUTPUT_SCHEMA,input=dict(goal='非運動protocol fixture'))
calls=[]
def fixture(path,body,timeout):
    calls.append(dict(path=path,body=body,timeout=timeout))
    assert path=='/v1/chat/completions' and timeout==80
    response={'choices':[{'finish_reason':'stop','message':{'content':'{"skill_id":"WAIT","reason_summary":"fixture","expected_effect":"fixture"}'}}]}
    return response,json.dumps(response)
scope['http']=fixture;handled=set();results=[]
def request(name,value):
    p=mailbox/(name+'.request');p.write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False));return p
def process(p):return scope['process_request'](p,handled)
p=request('normal',q);assert process(p)=='processed';parse(json.loads((mailbox/'normal.answer').read_text())['actual']);n=len(calls)
p.write_text('{');assert process(p)=='already_handled' and len(calls)==n
results.append(dict(case='normal_and_duplicate_id',pass_=True,http_calls=n))
p=request('old-answer',q);(mailbox/'old-answer.answer').write_text('old-answer-sentinel');assert process(p)=='preexisting_rejected' and len(calls)==n
assert (mailbox/'old-answer.answer').read_text()=='old-answer-sentinel'
p=request('old-started',q);(mailbox/'old-started.started').write_text('old');assert process(p)=='preexisting_rejected' and not (mailbox/'old-started.answer').exists()
results.append(dict(case='preexisting_answer_and_started_never_reused',pass_=True))
p=request('invalid-json','{');assert process(p)=='invalid';assert 'error' in json.loads((mailbox/'invalid-json.answer').read_text())
def timeout(*args):raise TimeoutError('L17 injected HTTP timeout fixture, no inference')
scope['http']=timeout;p=request('http-timeout',q);assert process(p)=='processed';r=json.loads((mailbox/'http-timeout.answer').read_text());assert 'error' in r and 'actual' not in r
results.append(dict(case='HTTP80s_timeout_handler_fault_injection',pass_=True,real_80s_wait=False))
def bad(*args):return {'bad':'response'},'{"bad":"response"}'
scope['http']=bad;p=request('abnormal-http',q);assert process(p)=='processed';r=json.loads((mailbox/'abnormal-http.answer').read_text());assert 'error' in r and 'actual' not in r
assert not list(mailbox.glob('*.tmp'))
results.append(dict(case='abnormal_HTTP_response_and_atomic_rename',pass_=True))
(out/'result.json').write_text(json.dumps(dict(status='PASS',fixture_only=True,results=results,original_contract_rows=9,physical_dispatches=0,real_llm='separate evidence/L15 and L17 actual mailbox'),indent=2))
