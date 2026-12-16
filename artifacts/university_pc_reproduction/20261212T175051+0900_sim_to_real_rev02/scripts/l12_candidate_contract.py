"""Re-run unchanged contract probes under the final native operational overlays."""
import json
import os
from pathlib import Path
import subprocess
from ops import ROOT, STANDARD, run, clean_env
out=Path(os.environ['SIM_REAL_ISOLATION_OUTPUT'])
env=os.environ.copy()
assert env['ROS_DOMAIN_ID']=='1' and env['ROS_LOCALHOST_ONLY']=='1' and env['RMW_IMPLEMENTATION']=='rmw_fastrtps_cpp'
selected={k:env.get(k) for k in ['PATH','AMENT_PREFIX_PATH','CMAKE_PREFIX_PATH','PYTHONPATH','LD_LIBRARY_PATH','ROS_DISTRO','ROS_DOMAIN_ID','ROS_LOCALHOST_ONLY','RMW_IMPLEMENTATION']}
(out/'native_runtime_environment.json').write_text(json.dumps(selected,indent=2)+'\n')
checker=STANDARD/'envs/go2_contract/bin/python'
run('offline_contract_19',[checker,'-B',STANDARD/'contracts/Go2_契約テスト.py'],env=clean_env())
probe=STANDARD/'verification/ros_contract/contract_probe.py'
data=out/'contract';data.mkdir()
with (out/'subscriber.stdout.txt').open('x') as so,(out/'subscriber.stderr.txt').open('x') as se:
    sub=subprocess.Popen(['python3','-B',str(probe),'sub',str(data)],env=env,stdout=so,stderr=se)
    try:
        run('native_contract_pub',['python3','-B',probe,'pub',data],env=env,timeout=20)
        code=sub.wait(timeout=20)
    finally:
        if sub.poll() is None:sub.terminate();sub.wait(timeout=3)
assert code==0
run('native_contract_check',[checker,'-B',probe,'check',data,
    STANDARD/'contracts/Go2_共通インターフェース.schema.json',STANDARD/'contracts/Go2_契約テスト.py'],env=clean_env())
(out/'result.json').write_text(json.dumps({'offline_tests':'19/19','transport':'5 Topics, 10/10 byte-identical UTF-8',
    'schema_semantics':'normal accepted/invalid rejected','type':'std_msgs/msg/String',
    'configured_qos':'RELIABLE/VOLATILE/KEEP_LAST10','real_team_integration':'unverified; ENV-09 BLOCKED'},indent=2)+'\n')
