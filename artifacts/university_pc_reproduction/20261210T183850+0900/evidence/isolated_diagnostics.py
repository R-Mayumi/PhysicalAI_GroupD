"""One-session diagnostic, only runs after independently checking isolation."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

SCRIPT_DIRECTORY = Path(__file__).resolve().parent
OUT = Path(os.environ.get('REPRO_DIAGNOSTIC_OUTPUT', str(SCRIPT_DIRECTORY)))
OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('audit', SCRIPT_DIRECTORY/'collect_environment.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
audit.OUT = OUT
audit.COMMANDS = OUT/'commands.jsonl'
parent = json.loads(os.environ['REPRO_PARENT_NAMESPACES'])
child = {name: os.readlink('/proc/self/ns/'+name) for name in ['user','net','pid']}
assert all(child[name] != parent[name] for name in child), (parent, child)
assert os.getpid() == 1, os.getpid()
assert os.environ['ROS_DOMAIN_ID'] == '1'
assert os.environ['ROS_LOCALHOST_ONLY'] == '1'
assert os.environ['RMW_IMPLEMENTATION'] == 'rmw_fastrtps_cpp'
subprocess.run(['ip','link','set','lo','up'], check=True)
links = json.loads(subprocess.check_output(['ip','-j','link','show']))
routes4 = json.loads(subprocess.check_output(['ip','-j','route','show','table','all']))
routes6 = json.loads(subprocess.check_output(['ip','-j','-6','route','show','table','all']))
assert [link['ifname'] for link in links] == ['lo'], links
assert not any(route.get('dst') == 'default' for route in routes4+routes6)
gate = {'status':'PASS','parent_namespaces':parent,'child_namespaces':child,
        'pid':os.getpid(),'interfaces':links,'routes4':routes4,'routes6':routes6,
        'environment':{k:os.environ[k] for k in ['ROS_DOMAIN_ID','ROS_LOCALHOST_ONLY','RMW_IMPLEMENTATION']},
        'formal_acceptance':False}
(OUT/'isolation_gate.json').write_text(json.dumps(gate,indent=2)+'\n')
print('Isolation verified: separate user/net/PID namespaces, lo only, no default route.',flush=True)

prefix = '/home/scg-hp2/miniforge3/envs/ros_ai'
python = prefix+'/bin/python'
env = os.environ.copy()
env['PATH'] = prefix+'/bin:'+env['PATH']
env['ROS_LOG_DIR'] = str(OUT/'ros_diagnostic_logs')
Path(env['ROS_LOG_DIR']).mkdir(exist_ok=True)
env['AMENT_PREFIX_PATH'] = prefix
env['LD_LIBRARY_PATH'] = prefix+'/lib'
for key in ['CYCLONEDDS_URI','FASTRTPS_DEFAULT_PROFILES_FILE','FASTDDS_DEFAULT_PROFILES_FILE',
            'ROS_DISCOVERY_SERVER','RMW_FASTRTPS_USE_QOS_FROM_XML','PYTHONPATH']:
    env.pop(key,None)

if not os.environ.get('REPRO_ROS_ONLY'):
    audit.run('sdk_import_isolated',[python,'-B','-c',
        'import importlib.metadata as m; from unitree_sdk2py.core.channel import ChannelSubscriber; '
        'print("SDK2 Python",m.version("unitree-sdk2py"),"channel import only; no participant created")'],env=env)
    audit.run('pip_check_ros_ai',[python,'-B','-m','pip','check'],env=env)
    audit.run('pip_check_venv_ai',[str(audit.ROOT/'.venv-ai/bin/python'),'-B','-m','pip','check'],env=env)

subscriber_argv=[python,'-B',str(SCRIPT_DIRECTORY/'ros_diagnostic.py'),'subscriber']
subscriber=subprocess.Popen(subscriber_argv,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    audit.run('ros_publisher_isolated',[python,'-B',str(SCRIPT_DIRECTORY/'ros_diagnostic.py'),'publisher'],timeout=12,env=env)
    stdout,stderr=subscriber.communicate(timeout=15)
except BaseException:
    subscriber.terminate()
    stdout,stderr=subscriber.communicate(timeout=3)
    raise
finally:
    (OUT/'ros_subscriber_isolated.stdout.txt').write_text(stdout)
    (OUT/'ros_subscriber_isolated.stderr.txt').write_text(stderr)
    with audit.COMMANDS.open('a') as stream:
        stream.write(json.dumps({'label':'ros_subscriber_isolated','argv':subscriber_argv,
                                 'exit_code':subscriber.returncode,'namespace':child})+'\n')
print('ROS subscriber exit code:',subscriber.returncode,flush=True)

# Passive pre-existing MJCF probe only. Never starts the Guide Controller.
if not os.environ.get('REPRO_ROS_ONLY'):
    render_env=env.copy()
    render_env['MUJOCO_GL']='egl'
    audit.run('mujoco_passive_isolated',[str(audit.ROOT/'.venv-ai/bin/python'),'-B',
        str(audit.ROOT/'tools/physical_ai/check_mujoco.py'),'--render','--output',str(OUT/'mujoco_passive.json')],
        timeout=20,env=render_env)
    audit.run('vulkan_isolated',['vulkaninfo','--summary'],timeout=15,env=env)
audit.run('sockets_isolated_after',['ss','-H','-lntu'])
remaining = []
for path in Path('/proc').iterdir():
    if path.name.isdigit() and int(path.name) != os.getpid():
        try: remaining.append({'pid':int(path.name),'comm':(path/'comm').read_text().strip()})
        except FileNotFoundError: pass
(OUT/'isolated_processes_after.json').write_text(json.dumps(remaining,indent=2)+'\n')
assert not remaining, remaining
