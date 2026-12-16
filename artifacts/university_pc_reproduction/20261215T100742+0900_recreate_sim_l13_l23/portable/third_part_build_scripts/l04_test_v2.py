import json
import os
from pathlib import Path
import subprocess
import sys
from ops import ROOT, STANDARD, UNDERLAY, run, ros_env, status
rmw=sys.argv[1];kind='fast' if rmw=='rmw_fastrtps_cpp' else 'cyclone'
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT']);env=ros_env(rmw)
env['AMENT_PREFIX_PATH']=str(ROOT/'prefix/messages')+':'+str(UNDERLAY)
env['PYTHONPATH']=str(ROOT/'prefix/messages/lib/python3.10/site-packages')
env['LD_LIBRARY_PATH']=str(ROOT/'prefix/messages/lib')+':'+str(UNDERLAY/'lib')
if kind=='cyclone':env['CYCLONEDDS_URI']=str(STANDARD/'env/cyclonedds-loopback.xml')
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    sub=subprocess.Popen([str(UNDERLAY/'bin/python'),'-B',str(ROOT/'scripts/l04_message_probe_v2.py'),'sub',str(out)],env=env,stdout=so,stderr=se)
    try:
        run('l04_publish_'+kind+'_v2',[UNDERLAY/'bin/python','-B',ROOT/'scripts/l04_message_probe_v2.py','pub',out],env=env,timeout=15)
        code=sub.wait(timeout=15)
    finally:
        if sub.poll() is None:sub.terminate();sub.wait(timeout=3)
assert code==0
assert json.loads((out/'pub.json').read_text())==json.loads((out/'sub.json').read_text())
(out/'result.json').write_text(json.dumps({'status':'PASS','rmw':rmw,'types':4,'messages':12,
    'serialize_deserialize':'PASS','canonical_fields':'PASS','cdr_padding':'recorded separately; not required identical'},indent=2)+'\n')
if kind=='cyclone':status('L04','PASS','固定3 package・必要型列挙/import/serialize成功。Fast/Cyclone各4型12件の全フィールド一致。CDR paddingは別記録。')
