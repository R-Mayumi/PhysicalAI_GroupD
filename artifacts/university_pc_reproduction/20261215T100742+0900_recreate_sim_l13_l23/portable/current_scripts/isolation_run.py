import json,os,sys
from ops import ROOT,run,evidence
loop,trial,script,*args=sys.argv[1:]
out=evidence(loop,trial)
parent=json.dumps({n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']})
code,so,se=run(loop,'namespace',['unshare','--user','--map-root-user','--mount','--pid','--net','--fork','--kill-child','--mount-proc',
    '/usr/bin/python3','-B',ROOT/'scripts/isolate.py',out,parent,'/usr/bin/python3','-B',ROOT/'scripts'/script,*args],timeout=650,required=False,trial=trial)
print(so[-3500:]);print(se[-2000:],file=sys.stderr)
raise SystemExit(code)
