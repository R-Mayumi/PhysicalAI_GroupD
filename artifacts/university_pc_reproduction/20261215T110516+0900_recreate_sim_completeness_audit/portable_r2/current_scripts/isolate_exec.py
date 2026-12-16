"""Verify namespace gate, then replace PID 1 with the original owned supervisor."""
import json,os,subprocess,sys
from pathlib import Path
out=Path(sys.argv[1]);parent=json.loads(sys.argv[2]);argv=sys.argv[3:]
child={n:os.readlink('/proc/self/ns/'+n) for n in parent}
assert os.getpid()==1 and all(parent[n]!=child[n] for n in parent)
subprocess.run(['/usr/sbin/ip','link','set','lo','up'],check=True)
def ip(*args):return json.loads(subprocess.check_output(['/usr/sbin/ip','-j',*args]))
links=ip('link','show');r4=ip('-4','route','show','table','all');r6=ip('-6','route','show','table','all')
assert [x['ifname'] for x in links]==['lo'] and all(r.get('dev')=='lo' and r.get('dst')!='default' for r in r4+r6)
os.environ.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1')
(out/'isolation.json').write_text(json.dumps(dict(status='PASS',parent=parent,child=child,pid=os.getpid(),links=links,routes4=r4,routes6=r6),indent=2))
os.execvpe(argv[0],argv,os.environ)
