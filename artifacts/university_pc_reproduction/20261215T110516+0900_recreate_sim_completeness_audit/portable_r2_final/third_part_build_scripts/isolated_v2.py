"""Fresh isolation with bounded graceful-drain wait for asynchronously stopping ROS daemons."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from ops import ROOT, run, clean_env

if sys.argv[1]=='launch':
    label,*argv=sys.argv[2:]
    out=ROOT/'evidence'/label;out.mkdir()
    env=clean_env()
    env['SIM_REAL_PARENT_NS']=json.dumps({n:os.readlink('/proc/self/ns/'+n) for n in ['user','pid','net']})
    env['SIM_REAL_COMMAND_PREFIX']=label+'__'
    code,stdout,stderr=run(label,['unshare','--user','--map-root-user','--mount','--pid','--net','--fork','--mount-proc',
        '/usr/bin/python3','-B',__file__,'entry',str(out),*argv],env=env,timeout=240,required=False)
    print(stdout[-3500:])
    if code:print(stderr[-3500:],file=sys.stderr)
    raise SystemExit(code)

out=Path(sys.argv[2]);argv=sys.argv[3:]
parent=json.loads(os.environ['SIM_REAL_PARENT_NS'])
child={n:os.readlink('/proc/self/ns/'+n) for n in parent}
assert os.getpid()==1 and all(parent[n]!=child[n] for n in parent)
subprocess.run(['ip','link','set','lo','up'],check=True)
links=json.loads(subprocess.check_output(['ip','-j','link','show']))
routes4=json.loads(subprocess.check_output(['ip','-j','-4','route','show','table','all']))
routes6=json.loads(subprocess.check_output(['ip','-j','-6','route','show','table','all']))
assert [x['ifname'] for x in links]==['lo']
assert not any(r.get('dst')=='default' for r in routes4+routes6)
os.environ.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',SIM_REAL_ISOLATION_OUTPUT=str(out))
(out/'isolation.json').write_text(json.dumps({'status':'PASS','parent':parent,'child':child,'pid':os.getpid(),
 'links':links,'routes4':routes4,'routes6':routes6,'ros_domain_id':'1','ros_localhost_only':'1'},indent=2)+'\n')
code=subprocess.call(argv,env=os.environ)
observations=[];started=time.monotonic()
while True:
    while True:
        try:
            if os.waitpid(-1,os.WNOHANG)==(0,0):break
        except ChildProcessError:break
    remaining=[]
    for p in Path('/proc').iterdir():
        if p.name.isdigit() and int(p.name)!=1:
            try:remaining.append({'pid':p.name,'comm':(p/'comm').read_text().strip(),'state':(p/'stat').read_text().split()[2]})
            except FileNotFoundError:pass
    sockets=subprocess.check_output(['ss','-H','-lntu'],text=True)
    observations.append({'elapsed_s':time.monotonic()-started,'processes':remaining,'tcp_udp_listeners':sockets})
    if (not remaining and not sockets.strip()) or time.monotonic()-started>=5:break
    time.sleep(.1)
(out/'cleanup.json').write_text(json.dumps({'processes':remaining,'tcp_udp_listeners':sockets,'exit_code':code,
 'graceful_wait_sec':time.monotonic()-started,'observations':observations,
 'status':'PASS' if not remaining and not sockets.strip() else 'FAIL'},indent=2)+'\n')
assert not remaining and not sockets.strip(),(remaining,sockets)
raise SystemExit(code)
