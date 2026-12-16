import time
from unitree_sdk2py.core.channel import ChannelFactoryInitialize, ChannelPublisher, ChannelSubscriber
from unitree_sdk2py.idl.unitree_go.msg.dds_ import LowState_
from unitree_sdk2py.idl.default import unitree_go_msg_dds__LowState_
ChannelFactoryInitialize(1,'lo')
received=[]
sub=ChannelSubscriber('rt/sim_to_real_l05_sdk_python',LowState_)
sub.Init(lambda msg:received.append(msg.tick),10)
pub=ChannelPublisher('rt/sim_to_real_l05_sdk_python',LowState_);pub.Init()
msg=unitree_go_msg_dds__LowState_();msg.tick=42
for _ in range(30):
    pub.Write(msg)
    time.sleep(.1)
    if len(received)>=3:break
sub.Close();pub.Close()
assert len(received)>=3 and all(n==42 for n in received),received
print({'received':received,'domain':1,'interface':'lo','test_fixture_only':True})
