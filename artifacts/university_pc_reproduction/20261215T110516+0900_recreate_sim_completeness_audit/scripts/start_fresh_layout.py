import json
from audit_ops import *
standard=json.loads((BASELINE/'session.json').read_text())['existing_third_part']
run('fresh_portable_layout',['/usr/bin/python3','-B',BASELINE/'portable/bootstrap_native.py','--bundle',BASELINE/'portable','--destination',CANDIDATE,
    '--third-root',standard,'--ros-prefix','/home/scg-hp2/miniforge3/envs/ros_ai','--model',BASELINE/'downloads/Qwen3.5-4B-Q4_K_M.gguf'],timeout=120)
assert json.loads((CANDIDATE/'loop_results.json').read_text())=={}
