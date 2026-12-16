"""Read-only inheritance checks and unchanged distributed contract transport."""
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
from ops import ROOT, STANDARD, OLD, UNDERLAY, run, ros_env, clean_env, status

out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
old_standard=OLD/'workspaces/DTEAM_GO2_STANDARD'
sim_python=old_standard/'envs/go2_sim/bin/python'
contract_python=old_standard/'envs/go2_contract/bin/python'
for name,python in [('go2_sim',sim_python),('go2_contract',contract_python)]:
    run('l02_'+name+'_pip_check',[python,'-B','-m','pip','check'])
    run('l02_'+name+'_freeze',[python,'-B','-m','pip','freeze','--all'])
run('l02_fixed_imports',[sim_python,'-B','-c',
    'import importlib.metadata as m; import mujoco; from unitree_sdk2py.core.channel import ChannelPublisher; '
    'assert m.version("unitree-sdk2py")=="1.0.1"; assert m.version("mujoco")=="3.17.0"; '
    'print({x:m.version(x) for x in ["unitree-sdk2py","mujoco","numpy","cyclonedds"]})'])
run('l12_contract_19',[contract_python,'-B',STANDARD/'contracts/Go2_契約テスト.py'])
run('l01_passive_render',[sim_python,'-B','-c',
    'import os; os.environ["MUJOCO_GL"]="egl"; import mujoco,numpy as np; '
    f'm=mujoco.MjModel.from_xml_path({str(STANDARD/"upstream/unitree_mujoco/unitree_robots/go2/scene.xml")!r}); '
    'd=mujoco.MjData(m); '
    '[(mujoco.mj_step(m,d)) for _ in range(1000)]; '
    'assert m.nu==12 and np.isfinite(d.qpos).all(); '
    'r=mujoco.Renderer(m,height=480,width=640); r.update_scene(d); a=r.render(); '
    'assert a.shape==(480,640,3); print({"actuators":m.nu,"sim_time":d.time,"render_shape":a.shape,"passive_only":True}); r.close()'],timeout=30)

env=ros_env('rmw_fastrtps_cpp')
run('l03_ros_versions',[UNDERLAY/'bin/python','-B','-c',
    'import importlib.metadata as m; from pathlib import Path; '
    'import xml.etree.ElementTree as E; '
    f'p=Path({str(UNDERLAY)!r}); '
    'print({n:E.parse(p/"share"/n/"package.xml").getroot().findtext("version") for n in ["rclpy","rmw_fastrtps_cpp","fastrtps","rmw_cyclonedds_cpp","cyclonedds"]})'],env=env)
probe=STANDARD/'verification/ros_contract/contract_probe.py'
pubout=out/'contract';pubout.mkdir()
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    subscriber=subprocess.Popen([str(UNDERLAY/'bin/python'),'-B',str(probe),'sub',str(pubout)],env=env,stdout=so,stderr=se)
    try:
        run('l03_contract_publisher',[UNDERLAY/'bin/python','-B',probe,'pub',pubout],env=env,timeout=25)
        subcode=subscriber.wait(timeout=20)
    finally:
        if subscriber.poll() is None:subscriber.terminate();subscriber.wait(timeout=3)
assert subcode==0,subcode
run('l03_contract_check',[contract_python,'-B',probe,'check',pubout,
    STANDARD/'contracts/Go2_共通インターフェース.schema.json',STANDARD/'contracts/Go2_契約テスト.py'])
status('L01','PASS','固定入力・新規ext4作業先・native経路確定。隔離とEGL描画成功。reports/L01_REPORT.md参照。')
status('L03','PASS','読取り専用Conda Humble/Fast DDS。隔離内5 Topic/10件の原文・型・QoS・意味検査成功。回収はnamespace evidence参照。')
status('L12','進行中','原本契約19/19と5 Topic/10件成功。ENV-01〜08と班承認・実担当統合は別途判定。')
