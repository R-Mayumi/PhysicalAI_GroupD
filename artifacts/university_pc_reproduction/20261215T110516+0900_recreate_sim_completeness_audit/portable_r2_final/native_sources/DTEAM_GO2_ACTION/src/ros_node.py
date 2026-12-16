"""ROS transport. Fixture backend is loaded separately from the fixed motion backend."""
import argparse
import json
import os
from pathlib import Path
import signal
import sys
from threading import Event
import time

from adapter import Adapter, Admission, Authorization, Contract, pack, strict_load
from executors import isolation

# ROS-generated Humble messages need the OS NumPy. The contract venv stays first.
import os
sys.path.append(os.environ["DTEAM_ROS_PYTHON_SITE"])
import rclpy
from rclpy.qos import QoSProfile, HistoryPolicy, ReliabilityPolicy, DurabilityPolicy
from std_msgs.msg import String

def qos():
    return QoSProfile(history=HistoryPolicy.KEEP_LAST,depth=10,
                      reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--run",type=Path,required=True)
    p.add_argument("--outer-net",required=True)
    p.add_argument("--outer-pid",required=True)
    p.add_argument("--executor",choices=("fixture","physical"),required=True)
    p.add_argument("--observations",type=Path)
    a=p.parse_args()
    net,pid=isolation(a.outer_net,a.outer_pid)
    contract=Contract()
    auth=Authorization.load(a.run/"authorization.json",time.monotonic_ns())
    def audit(kind, **obj):
        with (a.run/("ACTION_"+kind.upper()+"_TRACE.jsonl" if kind!="dispatch" else "DISPATCH_TRACE.jsonl")).open(
                "a",encoding="utf-8") as f:
            f.write(pack(dict(session=auth.session,logged_mono_ns=time.monotonic_ns(),**obj))+"\n")
    stopping=Event()
    def stop(*_):
        stopping.set()
    def readiness():
        if stopping.is_set() or (a.run/"stop.request").exists():
            return {"session":auth.session,"netns":net,"stop_pending":True}
        state=strict_load((a.run/"readiness.json").read_text(encoding="utf-8"))
        if a.executor=="physical" and (type(state) is not dict or state.get("origin")!="supervised_simulator"):
            raise ValueError("FIXTURE_READINESS_CANNOT_AUTHORIZE_PHYSICAL_EXECUTION")
        return state
    admission=Admission(readiness,auth.session,net)
    if a.executor=="physical":
        if len(auth.ids)!=1 or a.observations is None or a.observations.resolve()!=a.run.resolve():
            raise RuntimeError("PHYSICAL_SESSION_MUST_OWN_SINGLE_OBSERVATION_DIRECTORY")
        from executors import FixedExecutor
        execute=FixedExecutor(a.run,a.observations,admission,stopping,a.outer_net,a.outer_pid,audit)
    else:
        from fixture_executor import fixture_executor
        execute=fixture_executor(a.run,stopping,audit)
    rclpy.init()
    signal.signal(signal.SIGINT,stop)
    signal.signal(signal.SIGTERM,stop)
    node=rclpy.create_node("act01_adapter")
    pub=node.create_publisher(String,"/groupd/action_result",qos())
    def publish(value, **meta):
        raw=pack(value)
        pub.publish(String(data=raw))
        audit("result",raw=raw,payload=value,**meta)
    adapter=Adapter(contract,auth,admission,execute,audit,publish,a.executor)
    node.create_subscription(String,"/groupd/action_request",lambda msg:adapter.receive(msg.data),qos())
    node.create_timer(.025,adapter.poll)
    (a.run/"adapter.ready").write_text(pack(dict(executor=a.executor,netns=net,pidns=pid)))
    try:
        while not stopping.is_set() and not (a.run/"stop.request").exists():
            rclpy.spin_once(node,timeout_sec=.10)
    finally:
        stopping.set()
        adapter.close()
        node.destroy_node()
        rclpy.try_shutdown()

if __name__=="__main__":
    main()
