import hashlib,json,os,sys
from pathlib import Path
from ops import ROOT,STANDARD,COGNITIVE,PERCEPTION,CONTRACT_PY,run,clean_env,evidence
trial=sys.argv[1];out=evidence('L20',trial);mailbox=ROOT/'mailboxes/vulkan-02'
assert (mailbox/'ready').is_file() and not (mailbox/'done').exists()
(out/'bridge').symlink_to(mailbox,target_is_directory=True)
parent={n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']}
code,so,se=run('L20','original_isolated_flow',['unshare','--user','--map-root-user','--mount','--net','--pid','--fork','--kill-child','--mount-proc',
    '/usr/bin/python3','-B',ROOT/'scripts/isolate_exec.py',out,json.dumps(parent),'/bin/bash','--noprofile','--norc',PERCEPTION/'src/isolated.sh',
    PERCEPTION,STANDARD,COGNITIVE,out,parent['net']],timeout=450,required=False,trial=trial)
(out/'outer.exit').write_text(str(code)+'\n');print(so[-2500:]);print(se[-2000:])
if code:raise SystemExit(code)
verified=out/'verified';verified.mkdir()
run('L20','original_evaluator',[CONTRACT_PY,'-B',PERCEPTION/'src/evaluate.py',out,verified,STANDARD],trial=trial)
