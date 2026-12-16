"""PID 1 gate: a new user/PID/network namespace, loopback only, owned cleanup."""
import json, os, signal, subprocess, sys, time
from pathlib import Path

out=Path(sys.argv[1]);parent=json.loads(sys.argv[2]);argv=sys.argv[3:]
child={n:os.readlink('/proc/self/ns/'+n) for n in parent}
assert os.getpid()==1 and all(parent[n]!=child[n] for n in parent)
subprocess.run(['/usr/sbin/ip','link','set','lo','up'],check=True)
def ip(*args):return json.loads(subprocess.check_output(['/usr/sbin/ip','-j',*args]))
links=ip('link','show');r4=ip('-4','route','show','table','all');r6=ip('-6','route','show','table','all')
assert [x['ifname'] for x in links]==['lo']
assert all(r.get('dev')=='lo' and r.get('dst')!='default' for r in r4+r6)
os.environ.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',RECREATE_ISOLATION_OUTPUT=str(out))
(out/'isolation.json').write_text(json.dumps(dict(status='PASS',parent=parent,child=child,pid=os.getpid(),
    links=links,routes4=r4,routes6=r6,ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1'),indent=2)+'\n')
code=subprocess.call(argv,env=os.environ)
observations=[];start=time.monotonic()
while True:
    while True:
        try:
            if os.waitpid(-1,os.WNOHANG)==(0,0):break
        except ChildProcessError:break
    remaining=[]
    for p in Path('/proc').iterdir():
        if p.name.isdigit() and int(p.name)!=1:
            try:remaining.append(dict(pid=p.name,comm=(p/'comm').read_text().strip(),state=(p/'stat').read_text().split()[2]))
            except FileNotFoundError:pass
    sockets=subprocess.check_output(['/usr/bin/ss','-H','-lntu'],text=True)
    observations.append(dict(elapsed_s=time.monotonic()-start,processes=remaining,tcp_udp_listeners=sockets))
    if (not remaining and not sockets.strip()) or time.monotonic()-start>=5:break
    time.sleep(.1)
(out/'cleanup.json').write_text(json.dumps(dict(status='PASS' if not remaining and not sockets.strip() else 'FAIL',
    processes=remaining,tcp_udp_listeners=sockets,exit_code=code,observations=observations),indent=2)+'\n')
assert not remaining and not sockets.strip(),(remaining,sockets)
raise SystemExit(code)
