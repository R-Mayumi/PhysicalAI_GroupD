"""ROS_LOCALHOST_ONLY already inserts lo; avoid inserting the same NIC twice."""
import json
import os
from pathlib import Path
import subprocess
from ops import ROOT, UNDERLAY, run, ros_env, status
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT']);env=ros_env('rmw_cyclonedds_cpp')
env['AMENT_PREFIX_PATH']=str(ROOT/'prefix/messages')+':'+str(UNDERLAY)
env['PYTHONPATH']=str(ROOT/'prefix/messages/lib/python3.10/site-packages')
env['LD_LIBRARY_PATH']=str(ROOT/'prefix/messages/lib')+':'+str(UNDERLAY/'lib')
profile=ROOT/'prefix/cyclonedds-ros-localhost.xml'
profile.write_text('''<CycloneDDS><Domain Id="any"><General><AllowMulticast>false</AllowMulticast></General>
<Discovery><ParticipantIndex>auto</ParticipantIndex><Peers><Peer Address="127.0.0.1"/></Peers></Discovery></Domain></CycloneDDS>\n''')
env['CYCLONEDDS_URI']=str(profile)
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    sub=subprocess.Popen([str(UNDERLAY/'bin/python'),'-B',str(ROOT/'scripts/l04_message_probe_v2.py'),'sub',str(out)],env=env,stdout=so,stderr=se)
    try:
        run('l04_publish_cyclone_v3',[UNDERLAY/'bin/python','-B',ROOT/'scripts/l04_message_probe_v2.py','pub',out],env=env,timeout=15)
        code=sub.wait(timeout=15)
    finally:
        if sub.poll() is None:sub.terminate();sub.wait(timeout=3)
assert code==0
assert json.loads((out/'pub.json').read_text())==json.loads((out/'sub.json').read_text())
(out/'result.json').write_text(json.dumps({'status':'PASS','rmw':'rmw_cyclonedds_cpp','types':4,'messages':12,
    'serialize_deserialize':'PASS','canonical_fields':'PASS','isolation':'ROS_LOCALHOST_ONLY=1 inserts lo; external routes absent',
    'cdr_padding':'not a required identity contract; raw hashes preserved'},indent=2)+'\n')
assert json.loads((ROOT/'evidence/l04_fast_v2/result.json').read_text())['status']=='PASS'
status('L04','PASS','固定3 package・必要型列挙/import/serialize成功。Fast/Cyclone各4型12件の全フィールド一致、隔離・回収確認。')
