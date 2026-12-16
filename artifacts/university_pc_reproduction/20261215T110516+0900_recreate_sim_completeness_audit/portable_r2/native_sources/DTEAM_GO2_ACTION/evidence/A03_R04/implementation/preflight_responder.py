"""No-motion ROS peer. Only accepts and rejects a contract request; no control publishers."""
import json
from pathlib import Path
import signal
import sys
import time

from adapter import Contract,response,pack,strict_load
from ros_node import String,qos,rclpy
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.signals import SignalHandlerOptions

out,mode=Path(sys.argv[1]),sys.argv[2]
contract=Contract()
context=Context()
rclpy.init(context=context,signal_handler_options=SignalHandlerOptions.NO)
stop=False
def stop_owned(*_):
    global stop
    stop=True
signal.signal(signal.SIGTERM,stop_owned)
signal.signal(signal.SIGINT,stop_owned)
node=rclpy.create_node("act01_preflight_responder",context=context)
executor=SingleThreadedExecutor(context=context)
executor.add_node(node)
pub=node.create_publisher(String,"/groupd/action_result",qos())
with (out/"peer_trace.jsonl").open("x",buffering=1) as stream:
    def receive(msg):
        moment=time.time_ns()
        request=strict_load(msg.data)
        contract.check("ActionRequest",request,moment)
        if not 0<=moment-request["timestamp_ns"]<=2_000_000_000:
            raise RuntimeError("stale request")
        stream.write(pack(dict(kind="request",raw=msg.data,wall_ns=moment))+"\n")
        if mode=="respond":
            result=response(request,time.time_ns(),"REJECTED","PREFLIGHT_NO_MOTION")
            contract.check("ActionResult",result,time.time_ns())
            raw=pack(result)
            pub.publish(String(data=raw))
            stream.write(pack(dict(kind="fixture_result",raw=raw,wall_ns=time.time_ns()))+"\n")
    sub=node.create_subscription(String,"/groupd/action_request",receive,qos())
    (out/"peer.ready").touch(exist_ok=False)
    try:
        end=time.monotonic()+10
        while not stop and time.monotonic()<end:
            executor.spin_once(timeout_sec=.04)
        if not stop:
            raise RuntimeError("peer deadline")
    finally:
        executor.remove_node(node)
        closed=executor.shutdown(timeout_sec=2)
        node.destroy_node()
        context.try_shutdown()
        with (out/"peer_lifecycle.json").open("x") as f:
            json.dump(dict(context_after_shutdown=context.ok(),executor_shutdown=closed,signal_handled=stop),f)
