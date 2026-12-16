"""Single ordinary-user entry for review and non-motion operation of this candidate."""
import argparse,fcntl,json,os,subprocess,sys,time
from pathlib import Path
from ops import ROOT,ACTION,COGNITIVE,PERCEPTION,STANDARD,BASE,CONTRACT_PY,clean_env,native_env

p=argparse.ArgumentParser(description='Native simulation candidate; fourth motion failed; sixth formal P04 has no Roy approval.')
p.add_argument('command',choices=['status','verify-assets','llm','cognitive','perception','p01','p02','stop','p04-readiness'])
a=p.parse_args()
def execute(argv,env=None):return subprocess.call([str(x) for x in argv],env=env or clean_env(),cwd=ROOT)
def same_process(pid,start):
    try:
        process=Path('/proc')/str(int(pid))
        return process.stat().st_uid==os.getuid() and process.joinpath('stat').read_text().rsplit(') ',1)[1].split()[19]==str(start)
    except (OSError,ValueError,TypeError):return False
def mailbox():
    candidates=[]
    for directory in (ROOT/'mailboxes').iterdir():
        if not (directory/'ready').exists() or (directory/'done').exists():continue
        record=ROOT/'evidence/L15'/directory.name
        if (record/'cleanup.json').exists():continue
        try:
            ready=json.loads((directory/'ready').read_text())
            owner=json.loads((record/'owned_server.json').read_text())
            if all(ready[k]==owner[k] for k in ['worker_pid','worker_start_ticks','server_pid','server_start_ticks']) and all(
                same_process(ready[p],ready[t]) for p,t in [('worker_pid','worker_start_ticks'),('server_pid','server_start_ticks')]):candidates.append(directory)
        except (OSError,ValueError,KeyError,TypeError):continue
    assert len(candidates)==1,'Start this candidate LLM in another terminal; exactly one live owned ready mailbox required.'
    return candidates[0]
if a.command=='status':print((ROOT/'LOOP_STATUS.md').read_text());raise SystemExit(0)
if a.command=='p04-readiness':
    print((ROOT/'reports/P04_READINESS.json').read_text());raise SystemExit(42)
if a.command=='verify-assets':
    manifest=ROOT/'RUNTIME_CANDIDATE_MANIFEST.sha256'
    if not manifest.exists():
        manifest=ROOT/'SOURCE_INPUT_MANIFEST.sha256'
        print('Source input integrity only; native runtime has not been sealed.',flush=True)
    raise SystemExit(execute(['sha256sum','--strict','-c',manifest]))
if a.command=='stop':
    for d in (ROOT/'mailboxes').iterdir():
        if (d/'ready').exists() and not (d/'done').exists():(d/'done').touch()
    # Original Action P01/P02 supervisors publish namespace.log, rather than isolation.json.
    directories={p.parent for pattern in ['isolation.json','namespace.log'] for p in (ROOT/'evidence').rglob(pattern)}
    for directory in directories:
        if any((directory/name).exists() for name in ['outer.exit','cleanup.json','cleanup.exit','status.exit','exit_code','inner.exit']):continue
        (directory/'stop.request').touch()
    print('Owned candidate stop markers written. Check each new cleanup report.');raise SystemExit(0)
if a.command=='llm':raise SystemExit(execute(['/usr/bin/python3','-B',ROOT/'scripts/llm_host.py','--trial','user-'+str(time.time_ns())]))
lock=(ROOT/'.simulator.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert not (STANDARD/'.simulation/active').exists(),'Stop and collect the existing third-part Simulator before starting this candidate.'
if a.command=='cognitive':
    raise SystemExit(execute(['/usr/bin/python3','-B',ROOT/'scripts/cognitive_trial.py','L17','user-safety-'+str(time.time_ns()),'safety',mailbox()]))
if a.command=='perception':
    trial='user-scan-'+str(time.time_ns());out=ROOT/'evidence/L20'/trial;out.mkdir()
    (out/'bridge').symlink_to(mailbox(),target_is_directory=True)
    parent={n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']}
    code=execute(['unshare','--user','--map-root-user','--mount','--net','--pid','--fork','--kill-child','--mount-proc',
        '/usr/bin/python3','-B',ROOT/'scripts/isolate_exec.py',out,json.dumps(parent),'/bin/bash','--noprofile','--norc',
        PERCEPTION/'src/isolated.sh',PERCEPTION,STANDARD,COGNITIVE,out,parent['net']])
    (out/'outer.exit').write_text(str(code)+'\n');raise SystemExit(code)
if a.command=='p01':
    env=clean_env();env['P01_RUN']='p01-'+str(time.time_ns())
    code=execute(['bash',ACTION/'evidence/A03_R04/implementation/p01.sh'],env)
    if code:raise SystemExit(code)
    code=execute([CONTRACT_PY,'-B',ACTION/'evidence/A03_R04/implementation/check_p01.py',STANDARD,ROOT/'evidence/L21'/env['P01_RUN']])
    if code:raise SystemExit(code)
    code=execute(['bash',ACTION/'tests/run_isolated.sh','outer'])
    if code:raise SystemExit(code)
    e=ROOT/'evidence/L22';e.mkdir(exist_ok=True)
    (e/'P01.status').write_text('PASS\n');(e/'P01_LOCAL_PROVENANCE.json').write_text(json.dumps(dict(actual_case=env['P01_RUN'],checker_exit=0,fixture_exit=0)))
    for name in ['debug','formal']:(e/name).mkdir(exist_ok=True)
    raise SystemExit(0)
if a.command=='p02':
    e=ROOT/'evidence/L22'
    label=next('p02-'+str(i).zfill(2) for i in range(2,100) if not (e/('trial.p02-'+str(i).zfill(2)+'.path')).exists() and not (e/'preflight'/('p02-'+str(i).zfill(2))).exists())
    code=execute(['/usr/bin/python3','-B',ROOT/'scripts/capture_local_fingerprints.py','pre',label])
    if code:raise SystemExit(code)
    code=execute(['bash',ACTION/'evidence/A03_R06/implementation/run_trial.sh',label,'debug'])
    post=execute(['/usr/bin/python3','-B',ROOT/'scripts/capture_local_fingerprints.py','after',label])
    if code:raise SystemExit(code)
    if post:raise SystemExit(post)
    out=Path((e/('trial.'+label+'.path')).read_text().strip())
    env=native_env();env['PYTHONPATH']=str(ACTION/'src')+':'+str(STANDARD/'envs/go2_contract/lib/python3.10/site-packages')+':'+env['PYTHONPATH']
    code=execute([BASE/'bin/python','-B',ACTION/'evidence/A03_R06/implementation/check_p02.py',out,STANDARD],env)
    if code:raise SystemExit(code)
    raise SystemExit(execute([BASE/'bin/python','-B',ACTION/'evidence/A03_R06/implementation/check_times.py','run',out],env))
