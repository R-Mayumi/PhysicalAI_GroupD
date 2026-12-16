import json,os,subprocess,time
from audit_ops import *
run('ordinary_entry_p01_patched',['bash',CANDIDATE/'RECREATE_SIM.sh','p01'],timeout=100)
out=ROOT/'evidence/ordinary_entry_p01_stop';out.mkdir()
before=set((CANDIDATE/'evidence/L21').glob('p01-*'))
with (out/'stdout.txt').open('x') as so,(out/'stderr.txt').open('x') as se:
    proc=subprocess.Popen(['bash',str(CANDIDATE/'RECREATE_SIM.sh'),'p01'],env=env(),stdout=so,stderr=se,start_new_session=True)
    (out/'owner.json').write_text(json.dumps(dict(pid=proc.pid,pgid=proc.pid,argv=proc.args)))
    try:
        deadline=time.monotonic()+30
        while True:
            new=[d for d in (CANDIDATE/'evidence/L21').glob('p01-*') if d not in before and d.is_dir()]
            ready=[d for d in new if (d/'discovery-timeout').is_dir()]
            if ready:trial,=ready;break
            assert proc.poll() is None and time.monotonic()<deadline
            time.sleep(.02)
        start=time.monotonic();run('stop_active_p01',['bash',CANDIDATE/'RECREATE_SIM.sh','stop'])
        code=proc.wait(timeout=15);delay=time.monotonic()-start
    finally:
        if proc.poll() is None:os.killpg(proc.pid,15);proc.wait(timeout=8)
assert code==130,(code,trial)
assert (trial/'outer.exit').read_text().strip()=='130'
assert (trial/'remaining_udp.log').read_text()==''
assert not (trial/'host_residual.log').read_text()
assert not (trial/'verification.json').exists()
actual=[d for d in trial.iterdir() if d.is_dir() and d.name in ['normal','discovery-timeout','before-send','response-timeout']]
assert not (trial/'before-send').exists() and not (trial/'response-timeout').exists()
report=dict(status='PASS_STOP_TEST',actual_command=['bash',str(CANDIDATE/'RECREATE_SIM.sh'),'p01'],trial=str(trial),operator_stop_exit=code,stop_latency_s=delay,remaining_udp_bytes=0,residual_processes=0,case_directories=[d.name for d in actual],not_counted_as_P01_pass=True,actual_skill_dispatches=0,Simulator_started=False)
(out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
