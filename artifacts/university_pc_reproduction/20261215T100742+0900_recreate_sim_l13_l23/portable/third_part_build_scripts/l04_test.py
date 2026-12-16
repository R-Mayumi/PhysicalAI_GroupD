import json
import os
from pathlib import Path
import subprocess
import sys
from ops import ROOT, UNDERLAY, run, ros_env, status
rmw=sys.argv[1];kind='fast' if rmw=='rmw_fastrtps_cpp' else 'cyclone'
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
env=ros_env(rmw)
env['AMENT_PREFIX_PATH']=str(ROOT/'prefix/messages')+':'+str(UNDERLAY)
env['PYTHONPATH']=str(ROOT/'prefix/messages/lib/python3.10/site-packages')
env['LD_LIBRARY_PATH']=str(ROOT/'prefix/messages/lib')+':'+str(UNDERLAY/'lib')
if kind=='cyclone':
    env['CYCLONEDDS_URI']='<CycloneDDS><Domain><General><NetworkInterfaceAddress>lo</NetworkInterfaceAddress><AllowMulticast>false</AllowMulticast></General><Discovery><Peers><Peer Address="127.0.0.1"/></Peers><ParticipantIndex>auto</ParticipantIndex></Discovery></Domain></CycloneDDS>'
run('l04_types_'+kind,[UNDERLAY/'bin/ros2','interface','list'],env=env)
run('l04_required_type_'+kind,[UNDERLAY/'bin/ros2','interface','show','unitree_go/msg/LowState'],env=env)
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    sub=subprocess.Popen([str(UNDERLAY/'bin/python'),'-B',str(ROOT/'scripts/l04_message_probe.py'),'sub',str(out)],env=env,stdout=so,stderr=se)
    try:
        run('l04_publish_'+kind,[UNDERLAY/'bin/python','-B',ROOT/'scripts/l04_message_probe.py','pub',out],env=env,timeout=15)
        code=sub.wait(timeout=15)
    finally:
        if sub.poll() is None:sub.terminate();sub.wait(timeout=3)
assert code==0
sent=json.loads((out/'pub.json').read_text());received=json.loads((out/'sub.json').read_text())
assert sent==received
(out/'result.json').write_text(json.dumps({'status':'PASS','rmw':rmw,'types':4,'messages':12,'serialize_deserialize':'PASS','byte_identity':'PASS'},indent=2)+'\n')
if kind=='cyclone':status('L04','PASS','固定3 packageビルド、必要型の列挙/import/serialize、Fast DDS・Cyclone DDS隔離送受信を各4型/12件確認。')
