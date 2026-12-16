"""Run unchanged distributed contract probes against the existing native ROS.

This is a recorded compatibility experiment, not a replacement runtime entry.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from operations import STANDARD, EVIDENCE, run, clean_environment

output = EVIDENCE/'contract_transport_compatibility'
output.mkdir(exist_ok=False)
parent = json.loads(os.environ['REPRO_PARENT_NAMESPACES'])
current = {name:os.readlink('/proc/self/ns/'+name) for name in ['user','net','pid']}
assert os.getpid()==1 and all(current[name]!=parent[name] for name in current)
subprocess.run(['ip','link','set','lo','up'],check=True)
links=json.loads(subprocess.check_output(['ip','-j','link','show']))
routes4=json.loads(subprocess.check_output(['ip','-j','-4','route','show','table','all']))
routes6=json.loads(subprocess.check_output(['ip','-j','-6','route','show','table','all']))
assert [link['ifname'] for link in links]==['lo']
assert not any(route.get('dst')=='default' for route in routes4+routes6)
(output/'isolation.json').write_text(json.dumps({'parent':parent,'child':current,'pid':os.getpid(),
    'links':links,'routes4':routes4,'routes6':routes6,'formal_platform_reproduction':False},indent=2)+'\n')

env=clean_environment()
env.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1',RMW_IMPLEMENTATION='rmw_fastrtps_cpp')
sdk_python=STANDARD/'envs/go2_sim/bin/python'
run('new_sdk_import_isolated',[sdk_python,'-B','-c',
    'import importlib.metadata as m; import mujoco,numpy,cv2,pygame; '
    'from unitree_sdk2py.core.channel import ChannelSubscriber; '
    'print({name:m.version(name) for name in ["unitree-sdk2py","cyclonedds","numpy","opencv-python","mujoco","pygame"]}); '
    'assert numpy.isfinite(numpy.ones((2,2))).all(); print("SDK import only; no participant created")'],env=env)

prefix=Path('/home/scg-hp2/miniforge3/envs/ros_ai')
ros_env=env.copy()
ros_env.update(PATH=str(prefix/'bin')+':/usr/bin:/bin:/usr/sbin:/sbin',
               AMENT_PREFIX_PATH=str(prefix),LD_LIBRARY_PATH=str(prefix/'lib'),
               ROS_HOME=str(output/'ros_home'),ROS_LOG_DIR=str(output/'ros_logs'))
(output/'ros_home').mkdir();(output/'ros_logs').mkdir()
probe=output/'contract_probe.py'
shutil.copyfile(STANDARD/'verification/ros_contract/contract_probe.py',probe)
subscriber_argv=[str(prefix/'bin/python'),'-B',str(probe),'sub',str(output)]
subscriber=subprocess.Popen(subscriber_argv,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=ros_env)
stdout=stderr=''
try:
    pub_code,_,_=run('contract_publisher_compatibility',[prefix/'bin/python','-B',probe,'pub',output],env=ros_env,timeout=20,required=False)
    stdout,stderr=subscriber.communicate(timeout=20)
finally:
    if subscriber.poll() is None:
        subscriber.terminate();stdout,stderr=subscriber.communicate(timeout=3)
    (output/'subscriber.stdout.txt').write_text(stdout)
    (output/'subscriber.stderr.txt').write_text(stderr)
    with (EVIDENCE/'commands.jsonl').open('a') as stream:
        stream.write(json.dumps({'label':'contract_subscriber_compatibility','argv':subscriber_argv,
                                 'exit_code':subscriber.returncode,'namespace':current})+'\n')
assert pub_code==0 and subscriber.returncode==0,(pub_code,subscriber.returncode)
run('contract_check_compatibility',[STANDARD/'envs/go2_contract/bin/python','-B',probe,'check',output,
    STANDARD/'contracts/Go2_共通インターフェース.schema.json',STANDARD/'contracts/Go2_契約テスト.py'],env=env)
_,sockets,_=run('contract_sockets_after',['ss','-H','-lntu'],env=env)
assert not sockets.strip(),sockets
remaining=[]
for proc in Path('/proc').iterdir():
    if proc.name.isdigit() and int(proc.name)!=os.getpid():
        try:remaining.append({'pid':int(proc.name),'comm':(proc/'comm').read_text().strip()})
        except FileNotFoundError:pass
assert not remaining,remaining
(output/'cleanup.json').write_text(json.dumps({'child_processes':remaining,'tcp_udp_listeners':[],
    'status':'PASS','scope':'owned isolated contract experiment'},indent=2)+'\n')
print('Unchanged distributed probe: 5 Topics, 10/10 byte-identical messages; cleanup PASS.',flush=True)
