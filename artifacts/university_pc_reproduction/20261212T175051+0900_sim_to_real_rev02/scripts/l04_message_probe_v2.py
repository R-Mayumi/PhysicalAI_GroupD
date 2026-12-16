"""Compare ROS field values; CDR padding bytes are not a payload identity contract."""
import hashlib
import json
from pathlib import Path
import sys
import time
import rclpy
from rclpy.serialization import serialize_message, deserialize_message
from rosidl_runtime_py.convert import message_to_ordereddict
from unitree_go.msg import LowState, SportModeState
from unitree_hg.msg import LowState as HGLowState
from unitree_api.msg import Request
types={'go_low':LowState,'sport':SportModeState,'hg_low':HGLowState,'request':Request}
mode,where=sys.argv[1:];out=Path(where)
data={key:[] for key in types};cdr={key:[] for key in types}
def canonical(msg):
    return json.dumps(message_to_ordereddict(msg),sort_keys=True,separators=(',',':'),allow_nan=False)
def record(key,msg):
    data[key].append(hashlib.sha256(canonical(msg).encode()).hexdigest())
    cdr[key].append(hashlib.sha256(serialize_message(msg)).hexdigest())
rclpy.init();node=rclpy.create_node('sim_real_l04_'+mode)
try:
    if mode=='sub':
        def handler(key):return lambda msg:record(key,msg)
        subs=[node.create_subscription(t,'/sim_real_l04/'+key,handler(key),10) for key,t in types.items()]
        deadline=time.monotonic()+12
        while not all(len(v)>=3 for v in data.values()) and time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.1)
        assert all(len(v)==3 for v in data.values()),data
    else:
        pubs={key:node.create_publisher(t,'/sim_real_l04/'+key,10) for key,t in types.items()}
        deadline=time.monotonic()+8
        while not all(p.get_subscription_count()==1 for p in pubs.values()):
            assert time.monotonic()<deadline,'discovery timeout'
            rclpy.spin_once(node,timeout_sec=.1)
        for key,t in types.items():
            msg=t()
            if hasattr(msg,'tick'):msg.tick=42
            if hasattr(msg,'position'):msg.position=[.25,0.,.3]
            if hasattr(msg,'parameter'):msg.parameter='sim-to-real L04 local fixture'
            assert canonical(deserialize_message(serialize_message(msg),t))==canonical(msg)
            (out/(key+'_fixture.json')).write_text(canonical(msg)+'\n')
            for _ in range(3):pubs[key].publish(msg);record(key,msg)
        deadline=time.monotonic()+2
        while time.monotonic()<deadline:rclpy.spin_once(node,timeout_sec=.1)
    (out/(mode+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    (out/(mode+'_cdr_sha256.json')).write_text(json.dumps(cdr,indent=2)+'\n')
finally:node.destroy_node();rclpy.shutdown()
