"""Separate ROS process; controlled request source and actual result subscriber."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

from adapter import Contract, pack
from ros_node import qos
import rclpy
from std_msgs.msg import String

run=Path(sys.argv[1])
contract=Contract()
ids=("good","busy","admission","stale","future","missing","extra","badtype","distance","target","mock","real","goto","stop","stand","badfield")
(run/"authorization.json").write_text(pack(dict(session="a02-test",skill="FORWARD_050",request_ids=["a02-test:"+x for x in ids])))
rclpy.init()
node=rclpy.create_node("act01_independent_client")
pub=node.create_publisher(String,"/groupd/action_request",qos())
messages=[]
def receive(msg):
    raw=msg.data
    obj=json.loads(raw)
    contract.check("ActionResult",obj,time.time_ns())
    assert obj["status"]!="SUCCEEDED"
    messages.append(obj)
    with (run/"client_results.jsonl").open("a") as f:
        f.write(pack(dict(raw=raw,payload=obj,sha256=hashlib.sha256(raw.encode()).hexdigest()))+"\n")
node.create_subscription(String,"/groupd/action_result",receive,qos())

def wait_for(pred, seconds=5):
    finish=time.monotonic()+seconds
    while not pred():
        if time.monotonic()>=finish:
            raise AssertionError("condition timeout, results="+repr(messages))
        rclpy.spin_once(node,timeout_sec=.035)

def request(name,**kw):
    return dict(schema_version="1.0",timestamp_ns=time.time_ns(),clock="system",frame_id="odom",
                request_id="a02-test:"+name,profile="simulation",action="forward_distance",timeout_s=27.,
                target={"distance_m":.5,"duration_s":None,"speed_mps":None}) | kw

def send(obj):
    raw=obj if isinstance(obj,str) else pack(obj)
    pub.publish(String(data=raw))
    with (run/"client_requests.jsonl").open("a") as f:
        f.write(pack(dict(raw=raw))+"\n")

def expect(obj,status,reason):
    before=len(messages)
    send(obj)
    wait_for(lambda:len(messages)>before)
    x=messages[-1]
    assert (x["request_id"],x["status"],x["reason"])==(obj["request_id"],status,reason),x

def readiness(**kw):
    record=dict(session="a02-test",netns=os.readlink("/proc/self/ns/net"),simulator_ready=True,
                controller_ready=True,observation_valid=True,scene_verified=True,corridor_clear=True,
                standing=True,stationary=True,prior_abnormal=False,stop_pending=False,
                monotonic_ns=time.monotonic_ns(),timestamp_ns=time.time_ns(),origin="non_motion_fixture")
    tmp=run/"readiness.tmp"
    tmp.write_text(pack(record|kw))
    tmp.replace(run/"readiness.json")

try:
    wait_for(lambda:(run/"adapter.ready").exists() and pub.get_subscription_count()==1,10)
    wait_for(lambda:len(node.get_publishers_info_by_topic("/groupd/action_result"))==1)
    graph={name:types for name,types in node.get_topic_names_and_types()}
    assert graph["/groupd/action_request"]==["std_msgs/msg/String"]
    assert graph["/groupd/action_result"]==["std_msgs/msg/String"]
    assert "/control_input" not in graph and "/dynamic_joint_states" not in graph
    found={}
    for topic in ("/groupd/action_request","/groupd/action_result"):
        wait_for(lambda:len(node.get_publishers_info_by_topic(topic))==1 and
                 len(node.get_subscriptions_info_by_topic(topic))==1)
        found[topic]=[]
        for endpoint in (node.get_publishers_info_by_topic(topic)[0],node.get_subscriptions_info_by_topic(topic)[0]):
            q=endpoint.qos_profile
            assert q.reliability.name=="RELIABLE" and q.durability.name=="VOLATILE"
            found[topic].append(dict(node=endpoint.node_name,type=endpoint.topic_type,reliability=q.reliability.name,
                                     durability=q.durability.name,history=q.history.name,depth=q.depth))
    (run/"topic_graph.json").write_text(pack(dict(topics=graph, endpoints=found)))

    send('{')
    send('{"request_id":"x","request_id":"y"}')
    obj=request("missing"); del obj["target"]["duration_s"]
    expect(obj,"REJECTED","INVALID_CONTRACT")
    expect(request("extra",skill_id="FORWARD_050"),"REJECTED","INVALID_CONTRACT")
    expect(request("badtype",timeout_s="27"),"REJECTED","INVALID_CONTRACT")
    expect(request("badfield",frame_id="base_link"),"REJECTED","INVALID_CONTRACT")
    for name,changes in (
        ("distance",dict(target=dict(distance_m=.6,duration_s=None,speed_mps=None))),
        ("target",dict(target=dict(distance_m=.5,duration_s=.5,speed_mps=1.))),
        ("mock",dict(profile="mock")),("real",dict(profile="real")),
        ("stop",dict(action="stop",target={})),("stand",dict(action="stand",target={})),
    ):
        expect(request(name,**changes),"NOT_SUPPORTED","UNREGISTERED_BINDING")
    expect(request("goto",action="goto_pose",frame_id="map",target=dict(x_m=0,y_m=0,yaw_rad=0)),
           "NOT_SUPPORTED","NOT_SUPPORTED")
    expect(request("unauthorized"),"REJECTED","REQUEST_NOT_AUTHORIZED")
    expect(request("stale",timestamp_ns=time.time_ns()-3_000_000_000),"REJECTED","REQUEST_STALE_OR_FUTURE")
    expect(request("future",timestamp_ns=time.time_ns()+3_000_000_000),"REJECTED","REQUEST_STALE_OR_FUTURE")
    readiness(corridor_clear=False)
    expect(request("admission"),"REJECTED","PHYSICAL_PREREQUISITE_MISSING")
    readiness()
    good=request("good")
    before=len(messages)
    send(good)
    event=run/"DISPATCH_TRACE.jsonl"
    wait_for(lambda:event.exists() and '"fixture_started"' in event.read_text())
    send(good)
    send(good|{"timestamp_ns":good["timestamp_ns"]+1})
    expect(request("busy"),"REJECTED","BUSY")
    (run/"fixture.release").touch()
    wait_for(lambda:len(messages)==before+2)
    result=messages[-1]
    assert result["request_id"]==good["request_id"] and result["status"]=="FAILED" and result["reason"]=="NON_MOTION_FIXTURE"
    send(good)
    wait_for(lambda:len(messages)==before+3)
    assert messages[-1]==result
    print("A–H ROS PASS: normal fixture dispatch, strict contract/meaning, auth, admission, busy, duplicates and result correlation")
    print("Independent ROS subscriber saw",len(messages),"schema-valid results; SUCCEEDED 0")
finally:
    (run/"stop.request").touch()
    node.destroy_node()
    rclpy.try_shutdown()
