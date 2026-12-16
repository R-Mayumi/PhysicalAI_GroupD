"""New native ABI/maps, fixed 19 contracts and independent 5-topic transport in two DDS profiles."""
import json, os, subprocess
from pathlib import Path
from ops import ROOT, STANDARD, BASE, SIM_PY, CONTRACT_PY, SCHEMA, run, clean_env, native_env

out=Path(os.environ['RECREATE_ISOLATION_OUTPUT']);trial=out.name
env=native_env();env.update(ROS_DOMAIN_ID='1',ROS_LOCALHOST_ONLY='1')
run('L14','contract_19',[CONTRACT_PY,'-B',STANDARD/'contracts/Go2_契約テスト.py'],trial=trial)
run('L14','native_abi',[BASE/'bin/python','-B','-c',
    'import json,os,sys,numpy,rclpy;from rclpy.impl.implementation_singleton import rclpy_implementation;'
    'from unitree_go.msg import LowState;from std_msgs.msg import String;'
    'rclpy.init();n=rclpy.create_node("recreate_native_abi");p=n.create_publisher(LowState,"/abi_probe",10);'
    'print(json.dumps({"python":sys.version,"prefix":sys.prefix,"numpy":numpy.__version__,"rclpy":rclpy.__file__,"rmw":rclpy.get_rmw_implementation_identifier(),"maps":open("/proc/self/maps").read()},indent=2));'
    'n.destroy_node();rclpy.shutdown()'],env=env,trial=trial)
run('L14','sdk_abi',[SIM_PY,'-B','-c',
    'import sys,json,numpy,mujoco;from unitree_sdk2py.core.channel import ChannelPublisher;'
    'print(json.dumps({"python":sys.version,"prefix":sys.prefix,"numpy":numpy.__version__,"mujoco":mujoco.__version__,"maps":open("/proc/self/maps").read()},indent=2))'],trial=trial)
run('L14','passive_render',[SIM_PY,'-B','-c',
    'import os;os.environ["MUJOCO_GL"]="egl";import mujoco,numpy as np;'
    f'm=mujoco.MjModel.from_xml_path({str(STANDARD/"upstream/unitree_mujoco/unitree_robots/go2/scene.xml")!r});d=mujoco.MjData(m);'
    '[mujoco.mj_step(m,d) for _ in range(1000)];assert m.nu==12 and np.isfinite(d.qpos).all();'
    'r=mujoco.Renderer(m,height=480,width=640);r.update_scene(d);a=r.render();assert a.shape==(480,640,3);'
    'print({"actuators":m.nu,"sim_time":d.time,"render_shape":a.shape,"commands":0});r.close()'],trial=trial,timeout=35)
probe=STANDARD/'verification/ros_contract/contract_probe.py'
for mode in ['fourth-sixth-unset-xml','fifth-explicit-xml']:
    current=env.copy()
    if mode.startswith('fifth'):current['FASTRTPS_DEFAULT_PROFILES_FILE']=str(STANDARD/'env/fastdds-loopback.xml')
    d=out/mode;d.mkdir()
    (d/'environment.json').write_text(json.dumps({k:current.get(k) for k in ['ROS_DOMAIN_ID','ROS_LOCALHOST_ONLY','RMW_IMPLEMENTATION','FASTRTPS_DEFAULT_PROFILES_FILE','PYTHONPATH','LD_LIBRARY_PATH','AMENT_PREFIX_PATH']},indent=2))
    with (d/'subscriber.stdout').open('x') as so,(d/'subscriber.stderr').open('x') as se:
        sub=subprocess.Popen([str(BASE/'bin/python'),'-B',str(probe),'sub',str(d)],env=current,stdout=so,stderr=se)
        try:
            run('L14',mode+'_pub',[BASE/'bin/python','-B',probe,'pub',d],env=current,trial=trial,timeout=25)
            assert sub.wait(timeout=20)==0
        finally:
            if sub.poll() is None:sub.terminate();sub.wait(timeout=3)
    run('L14',mode+'_check',[CONTRACT_PY,'-B',probe,'check',d,SCHEMA,STANDARD/'contracts/Go2_契約テスト.py'],trial=trial)
(out/'result.json').write_text(json.dumps(dict(status='PASS',contracts='19/19',transport='10/10 in each of 2 profiles',
    q_configured='RELIABLE/VOLATILE/KEEP_LAST10',q_remote_history='FastDDS reports UNKNOWN/depth0; configured10 checked in fixed source',physical_commands=0),indent=2)+'\n')
