"""Resume transport after fixing inventory's native-library package.xml assumption."""
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from ops import ROOT, STANDARD, OLD, UNDERLAY, run, ros_env, status

out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
versions=[]
for p in sorted((UNDERLAY/'conda-meta').glob('*.json')):
    m=json.loads(p.read_text())
    if m['name'] in ['ros-humble-rclpy','ros-humble-rclcpp','ros-humble-rmw-fastrtps-cpp',
                     'ros-humble-fastrtps','ros-humble-rmw-cyclonedds-cpp','ros-humble-cyclonedds']:
        versions.append({k:m.get(k) for k in ['name','version','build','url','sha256']})
(out/'ros_versions.json').write_text(json.dumps(versions,indent=2)+'\n')
env=ros_env('rmw_fastrtps_cpp')
probe=STANDARD/'verification/ros_contract/contract_probe.py'
pubout=out/'contract';pubout.mkdir()
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    subscriber=subprocess.Popen([str(UNDERLAY/'bin/python'),'-B',str(probe),'sub',str(pubout)],env=env,stdout=so,stderr=se)
    try:
        run('l03_contract_publisher_retry01',[UNDERLAY/'bin/python','-B',probe,'pub',pubout],env=env,timeout=25)
        subcode=subscriber.wait(timeout=20)
    finally:
        if subscriber.poll() is None:subscriber.terminate();subscriber.wait(timeout=3)
assert subcode==0,subcode
run('l03_contract_check_retry01',[OLD/'workspaces/DTEAM_GO2_STANDARD/envs/go2_contract/bin/python','-B',probe,'check',pubout,
    STANDARD/'contracts/Go2_共通インターフェース.schema.json',STANDARD/'contracts/Go2_契約テスト.py'])
status('L01','PASS','固定入力・新規ext4作業先・native経路確定。隔離とEGL描画成功。L01報告を作成する。')
status('L03','PASS','読取り専用Conda Humble/Fast DDS。隔離内5 Topic/10件の原文・型・QoS・意味検査成功。回収はnamespace evidence参照。')
status('L02','進行中','既存固定Python環境のpip check・import成功。C++依存を独立prefixへ整備する。')
status('L12','進行中','原本契約19/19と5 Topic/10件成功。ENV-01〜08と班承認・実担当統合は別途判定。')
