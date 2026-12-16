"""Use the actual normal entry to run and stop the rebuilt local LLM; no simulation."""
import ast,json,os,subprocess,time
from audit_ops import *
tag='_'+__import__('sys').argv[1] if len(__import__('sys').argv)>1 else ''
out=ROOT/('evidence/ordinary_entry_llm'+tag);out.mkdir()
before=set((CANDIDATE/'mailboxes').iterdir())
source=CANDIDATE/'scripts/native_entry.py';tree=ast.parse(source.read_text())
functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ['same_process','mailbox']]
scope=dict(ROOT=CANDIDATE,Path=Path,json=json,os=os)
exec(compile(ast.Module(body=functions,type_ignores=[]),str(source)+'::exact_functions','exec'),scope)
started=now()
with (out/'stdout.txt').open('x') as so,(out/'stderr.txt').open('x') as se:
    proc=subprocess.Popen(['bash',str(CANDIDATE/'RECREATE_SIM.sh'),'llm'],env=env(),stdout=so,stderr=se,start_new_session=True)
    (out/'owner.json').write_text(json.dumps(dict(pid=proc.pid,pgid=proc.pid,argv=proc.args,started_jst=started)))
    mailbox=None
    try:
        deadline=time.monotonic()+120
        while True:
            new=[p for p in (CANDIDATE/'mailboxes').iterdir() if p not in before and (p/'ready').is_file()]
            if new:mailbox,=new;break
            assert proc.poll() is None and time.monotonic()<deadline
            time.sleep(.1)
        assert scope['mailbox']()==mailbox
        original=json.loads((mailbox/'l15-native-probe.answer').read_text())['request']
        q=dict(system=original['messages'][0]['content'],schema=original['response_format']['json_schema']['schema'],input=json.loads(original['messages'][1]['content']))
        stem='audit-stop-during-inference';temp=mailbox/(stem+'.request.tmp');temp.write_text(json.dumps(q,ensure_ascii=False));temp.replace(mailbox/(stem+'.request'))
        deadline=time.monotonic()+10
        while not (mailbox/(stem+'.started')).exists():assert time.monotonic()<deadline;time.sleep(.01)
        assert not (mailbox/(stem+'.answer')).exists()
        stop_start=time.monotonic();run('stop_active_llm'+tag,['bash',CANDIDATE/'RECREATE_SIM.sh','stop'])
        code=proc.wait(timeout=100);stop_latency=time.monotonic()-stop_start
    finally:
        if proc.poll() is None:
            if mailbox is not None:(mailbox/'done').touch()
            try:proc.wait(timeout=100)
            except subprocess.TimeoutExpired:os.killpg(proc.pid,15);proc.wait(timeout=20)
assert code==0
trial=CANDIDATE/'evidence/L15'/mailbox.name
check=json.loads((trial/'cleanup.json').read_text());assert check['status']=='PASS'
assert (mailbox/'done').exists()
try:scope['mailbox']();rejected_after_stop=False
except AssertionError:rejected_after_stop=True
assert rejected_after_stop
answer=json.loads((mailbox/(stem+'.answer')).read_text());assert answer['finish']=='stop'
result=dict(status='PASS',real_local_LLM=True,normal_entry=['bash',str(CANDIDATE/'RECREATE_SIM.sh'),'llm'],trial=str(trial),mailbox=str(mailbox),live_owner_selected=True,closed_owner_rejected=True,stop_during_real_inference=True,stop_latency_s=stop_latency,cleanup=check,Simulator_started=False,physical_dispatches=0)
(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
