import json
import math
import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize,ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_,SportModeState_
ChannelFactoryInitialize(1,'lo')
counts={'low':0,'sport':0};first={}
def low(msg):
    motors=[float(m.q) for m in msg.motor_state[:12]]
    imu=[float(x) for x in msg.imu_state.quaternion]
    assert len(motors)==12 and all(math.isfinite(x) for x in motors+imu)
    counts['low']+=1;first.setdefault('low',{'motor_q':motors,'quaternion':imu,'tick':msg.tick})
def sport(msg):
    values=[float(x) for x in [*msg.position,*msg.velocity,*msg.imu_state.quaternion]]
    assert all(math.isfinite(x) for x in values)
    counts['sport']+=1;first.setdefault('sport',{'position':list(msg.position),'velocity':list(msg.velocity)})
subs=[]
for topic,kind,callback in [('rt/lowstate',LowState_,low),('rt/sportmodestate',SportModeState_,sport)]:
    s=ChannelSubscriber(topic,kind);s.Init(callback,10);subs.append(s)
try:
    deadline=time.monotonic()+10
    while time.monotonic()<deadline and min(counts.values())<30:time.sleep(.05)
finally:
    for s in subs:s.Close()
assert min(counts.values())>=30,counts
print(json.dumps({'counts':counts,'finite':True,'actuated_joints':12,'first':first,'passive_only':True}),flush=True)
