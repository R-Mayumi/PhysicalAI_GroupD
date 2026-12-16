import json,os,sys
from ops import ROOT,run,evidence
out=evidence('L14','native-01')
parent=json.dumps({n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']})
code,so,se=run('L14','namespace',['unshare','--user','--map-root-user','--mount','--pid','--net','--fork','--kill-child','--mount-proc',
    '/usr/bin/python3','-B',ROOT/'scripts/isolate.py',out,parent,'/usr/bin/python3','-B',ROOT/'scripts/l14_test.py'],timeout=150,required=False,trial=out.name)
print(so[-3000:]);print(se[-2000:],file=sys.stderr)
raise SystemExit(code)
