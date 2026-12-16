"""Activate unchanged controllers inside isolation, without standing or walking input."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time
from ops import ROOT, STANDARD, UNDERLAY, run, status
from control_env import build_env
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
env=build_env();guide=STANDARD/'upstream/r9_mujoco_controller_candidate/install_r9'
env['AMENT_PREFIX_PATH']=str(guide)+':'+env['AMENT_PREFIX_PATH']
env['PYTHONPATH']=str(guide/'lib/python3.10/site-packages')+':'+env['PYTHONPATH']
env['LD_LIBRARY_PATH']=':'.join([str(STANDARD/'r9_sdk2/lib'),str(guide/'lib'),
 str(ROOT/'prefix/glfw/usr/lib/x86_64-linux-gnu'),env['LD_LIBRARY_PATH']])
env.update(ROS_LOG_DIR=str(out/'ros_logs'),ROS_HOME=str(out/'ros_home'))
Path(env['ROS_LOG_DIR']).mkdir();Path(env['ROS_HOME']).mkdir()
processes=[];files=[];exitcodes=[]
try:
    for name,argv in [
        ('simulator',['stdbuf','-oL','-eL',str(STANDARD/'r9_mujoco_cpp/simulate_r9/build/unitree_mujoco'),'-r','go2','-s','scene.xml']),
        ('controller',[str(UNDERLAY/'bin/ros2'),'launch',str(STANDARD/'r9_mujoco_cpp/r9_c10_hardware_only.launch.py')])]:
        so=(out/(name+'.stdout.txt')).open('x');se=(out/(name+'.stderr.txt')).open('x');files.extend([so,se])
        p=subprocess.Popen(argv,cwd=STANDARD,env=env,stdout=so,stderr=se,start_new_session=True)
        processes.append((name,p));time.sleep(2)
        assert p.poll() is None,(name,p.returncode)
    for name in ['joint_state_broadcaster','unitree_guide_controller']:
        run('l07_spawn_'+name,[UNDERLAY/'bin/ros2','run','controller_manager','spawner',name,
            '--controller-manager','/controller_manager'],env=env,timeout=30)
    _,controllers,_=run('l07_active_controllers',[UNDERLAY/'bin/ros2','control','list_controllers'],env=env,timeout=15)
    assert all(name in controllers for name in ['joint_state_broadcaster','unitree_guide_controller'])
    assert sum('active' in line for line in controllers.splitlines())>=2,controllers
    log=(out/'controller.stdout.txt').read_text()+(out/'controller.stderr.txt').read_text()
    assert 'network_interface: lo, domain: 1' in log,log[-1500:]
    run('l07_joint_state_preflight',[UNDERLAY/'bin/python','-B',STANDARD/'tools/sim_interface_probe.py',out/'interfaces.txt'],env=env,timeout=20)
finally:
    for name,p in reversed(processes):
        if p.poll() is None:os.killpg(p.pid,signal.SIGTERM)
        try:code=p.wait(timeout=7)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid,signal.SIGKILL);code=p.wait(timeout=3)
        exitcodes.append({'name':name,'returncode':code})
    for f in files:f.close()
    run('l07_daemon_stop',[UNDERLAY/'bin/ros2','daemon','stop'],env=env,timeout=15,required=False)
    (out/'owned_process_exit.json').write_text(json.dumps(exitcodes,indent=2)+'\n')
status('L07','PASS','固定Guide6 packageと依存15 package構築、隔離内load/configure/activate、2 controller active、12関節/odometer/IMU有限を確認。立位はL09。')
