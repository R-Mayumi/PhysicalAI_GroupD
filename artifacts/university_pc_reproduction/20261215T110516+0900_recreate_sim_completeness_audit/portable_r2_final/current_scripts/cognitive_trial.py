"""One original cognitive session with precommitted trial ID and filesystem mailbox."""
import json,os,sys
from pathlib import Path
from ops import ROOT,COGNITIVE,run,clean_env,evidence
loop,trial,mode,mailbox=sys.argv[1:];out=evidence(loop,trial)
assert mode in ['motion','safety']
assert Path(mailbox,'ready').exists() and not Path(mailbox,'done').exists()
env=clean_env();env.update(L06_CODE=str(COGNITIVE/'l06'),L06_STANDARD=str(ROOT/'workspaces/COGNITIVE_STANDARD'),L06_BRIDGE=mailbox,L02_OBSERVATION=str(out/'state.json'))
parent={n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']}
code,so,se=run(loop,'original_supervisor',['unshare','--user','--map-root-user','--mount','--net','--pid','--fork','--kill-child','--mount-proc',
    '/usr/bin/python3','-B',ROOT/'scripts/isolate_exec.py',out,json.dumps(parent),'/bin/bash','--noprofile','--norc',COGNITIVE/'l06/stage/tools/sim_session.sh',
    ROOT/'workspaces/COGNITIVE_STANDARD',out,mode,parent['net']],env=env,timeout=380,required=False,trial=trial)
(out/'outer.exit').write_text(str(code)+'\n')
if (out/'isolation.json').exists():
    child=json.loads((out/'isolation.json').read_text())['child'];residual=[]
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                if any(os.readlink(p/'ns'/n)==child[n] for n in child):residual.append(p.name)
            except (OSError,PermissionError):pass
    (out/'host_residual.json').write_text(json.dumps(dict(pids=residual,status='PASS' if not residual else 'FAIL'),indent=2))
print(so[-2500:]);print(se[-2000:]);raise SystemExit(code)
