"""Humble client with named endpoint verification and explicit ROS ownership."""
import argparse
import re
import json
from pathlib import Path
import signal
import sys
import time

from adapter import Admission, Authorization, Contract, TARGET, SESSION_SECONDS, pack, strict_load
from gateway import QUEUE_AGE_NS, write
from executors import isolation
from ros_node import String, qos, rclpy
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.qos import QoSCompatibility, qos_check_compatible
from rclpy.signals import SignalHandlerOptions

REQUEST="/groupd/action_request"
RESULT="/groupd/action_result"

class TrialStop(Exception):
    pass

def main():
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("session")
    p.add_argument("outer_net")
    p.add_argument("outer_pid")
    p.add_argument("--mode",choices=("physical","prepare","preflight","fixture"),required=True)
    p.add_argument("--fail-before-send",action="store_true")
    p.add_argument("--mailbox",type=Path,required=True)
    a=p.parse_args()
    if a.fail_before_send and a.mode!="preflight":
        p.error("preflight only")
    root = Path(__file__).resolve().parents[1]/"runs"
    directory = a.mailbox.resolve(strict=True)
    if directory != root/a.session or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}",a.session):
        p.error("mailbox must be local to B03 and session must be fixed")
    if a.mode in {"fixture","physical"}:
        adapter_ready=strict_load((a.out/"adapter.ready").read_text())
        if adapter_ready["executor"] != a.mode:
            raise RuntimeError("ADAPTER_MODE_MISMATCH")
    net,_=isolation(a.outer_net,a.outer_pid)
    contract=Contract()
    expected="act01_preflight_responder" if a.mode=="preflight" else "act01_adapter"
    request_id=a.session+":fixed"
    context=Context()
    rclpy.init(context=context,signal_handler_options=SignalHandlerOptions.NO)
    node=None
    executor=None
    stop_signal=None
    code=1
    def stop(sig,_):
        nonlocal stop_signal
        stop_signal=sig
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGINT,stop)
    with (a.out/"endpoint_qos.jsonl").open("x",buffering=1) as qos_log, (a.out/"client_results.jsonl").open("x",buffering=1) as results:
        try:
            node=rclpy.create_node("act01_a03_independent_client",context=context)
            executor=SingleThreadedExecutor(context=context)
            executor.add_node(node)
            pub=node.create_publisher(String,REQUEST,qos())
            terminal=[]
            def receive(message):
                stamp=time.time_ns()
                obj=strict_load(message.data)
                contract.check("ActionResult",obj,stamp)
                results.write(pack(dict(raw=message.data, received_wall_ns=stamp,
                                        received_mono_ns=time.monotonic_ns(),payload=obj))+"\n")
                if obj["request_id"]!=request_id or (obj["frame_id"],obj["profile"])!=("odom","simulation"):
                    raise TrialStop("UNEXPECTED_RESPONSE")
                if obj["status"] not in {"ACCEPTED","RUNNING","STOPPING"}:
                    terminal.append(obj)
            sub=node.create_subscription(String,RESULT,receive,qos())
            def correct_endpoint(items, local_items, publisher):
                if len(items)!=1 or len(local_items)!=1:
                    return False
                remote=items[0]
                local=local_items[0].qos_profile
                offered,requested=(remote.qos_profile,local) if publisher else (local,remote.qos_profile)
                if (remote.node_name,remote.node_namespace,remote.topic_type)!=(expected,"/","std_msgs/msg/String"):
                    return False
                compatibility,reason=qos_check_compatible(offered,requested)
                q=remote.qos_profile
                qos_log.write(pack(dict(endpoint="result_publisher" if publisher else "request_subscription",
                     compatibility=compatibility.name,reason=reason,reliability=q.reliability.name,
                     durability=q.durability.name,liveliness=q.liveliness.name))+"\n")
                expected_qos=q.reliability.name=="RELIABLE" and q.durability.name=="VOLATILE"
                known_warning=(compatibility==QoSCompatibility.WARNING
                               and reason.strip().startswith("WARNING:")
                               and reason.strip().count(";")==1
                               and "liveliness" in reason and "system_default" in reason)
                return expected_qos and (compatibility==QoSCompatibility.OK or known_warning)
            def spin():
                if stop_signal is not None:
                    raise TrialStop(f"STOP_SIGNAL_{stop_signal}")
                executor.spin_once(timeout_sec=.04)
            end=time.monotonic()+ (2 if a.mode=="preflight" else 6)
            while True:
                incoming=node.get_publishers_info_by_topic(RESULT)
                outgoing=node.get_subscriptions_info_by_topic(REQUEST)
                if (node.count_publishers(RESULT)==1 and pub.get_subscription_count()==1
                        and correct_endpoint(incoming,node.get_subscriptions_info_by_topic(RESULT),True)
                        and correct_endpoint(outgoing,node.get_publishers_info_by_topic(REQUEST),False)):
                    break
                if time.monotonic()>=end:
                    raise TrialStop("DISCOVERY_TIMEOUT")
                spin()
            with (a.out/"client_discovery.json").open("x") as f:
                json.dump(dict(node=expected,request_type="std_msgs/msg/String",result_type="std_msgs/msg/String",
                               qos="RELIABLE/VOLATILE",mono_ns=time.monotonic_ns()),f)
            if a.mode=="prepare":
                code=0
                return code
            if a.fail_before_send:
                raise TrialStop("PREFLIGHT_BEFORE_SEND_FAILURE")
            queue=directory/f"{a.session}.queued.json"
            end=time.monotonic()+SESSION_SECONDS
            while not queue.is_file():
                if time.monotonic()>=end or (a.out/"stop.request").exists() or (a.out/"monitor.abort").exists():
                    raise TrialStop("QUEUE_TIMEOUT_OR_STOP")
                spin()
            item=strict_load(queue.read_text())
            expected_item=dict(session_id=a.session,request_id=request_id,skill_id="FORWARD_050",profile="simulation")
            if (set(item)!=set(expected_item)|{"queued_mono_ns"}
                or any(item[k]!=v for k,v in expected_item.items())
                or type(item["queued_mono_ns"]) is not int
                or not 0<=time.monotonic_ns()-item["queued_mono_ns"]<=QUEUE_AGE_NS
                or (a.out/"stop.request").exists() or (a.out/"monitor.abort").exists()):
                raise TrialStop("QUEUE_INVALID_OR_STALE")
            approved=Authorization.load(a.out/"authorization.json",time.monotonic_ns())
            if approved.session!=a.session or approved.ids!=frozenset({request_id}):
                raise TrialStop("LOCAL_AUTHORIZATION_MISMATCH")
            if a.mode=="physical":
                gate=Admission(lambda:json.loads((a.out/"readiness.json").read_text()),a.session,net)
                reason=gate.reject()
                if reason or (a.out/"monitor.abort").exists():
                    raise TrialStop(reason or "MONITOR_ABORT")
            if a.mode=="fixture":
                def live_readiness():
                    state=strict_load((a.out/"readiness.json").read_text())
                    if state.get("origin")!="supervised_simulator":
                        raise ValueError("live supervised Simulator required")
                    return state
                gate=Admission(live_readiness,a.session,net)
                reason=gate.reject()
                if reason or (a.out/"monitor.abort").exists():
                    raise TrialStop(reason or "MONITOR_ABORT")
            stamp=time.time_ns()
            obj=dict(schema_version="1.0",timestamp_ns=stamp,clock="system",frame_id="odom",request_id=request_id,
                     profile="simulation",timeout_s=27.0,action="forward_distance",target=TARGET)
            contract.check("ActionRequest",obj,stamp)
            wire=pack(obj)
            with (a.out/"client_request.json").open("x") as f:
                f.write(pack(dict(raw=wire,payload=obj,send_wall_ns=stamp,send_mono_ns=time.monotonic_ns())))
            pub.publish(String(data=wire))
            end=time.monotonic()+ (2 if a.mode=="preflight" else 34)
            while not terminal and time.monotonic()<end:
                spin()
            if not terminal:
                raise TrialStop("RESULT_TIMEOUT")
            end=time.monotonic()+.15
            while time.monotonic()<end:
                spin()
            valid=(len(terminal)==1 and (terminal[0]["status"],terminal[0]["reason"])==
                   ({"preflight":("REJECTED","PREFLIGHT_NO_MOTION"),"fixture":("FAILED","NON_MOTION_FIXTURE")}.get(a.mode,("SUCCEEDED","MEASURED_GOAL"))))
            if len(terminal)==1:
                actual=terminal[0]
                if a.mode=="fixture" and actual["status"]=="SUCCEEDED":
                    raise TrialStop("FIXTURE_SUCCESS_FORBIDDEN")
                if actual["status"]=="SUCCEEDED" and actual["stop_confirmed"] is not True:
                    raise TrialStop("STOP_NOT_CONFIRMED")
                write(directory/f"{a.session}.result.json",actual)
            if not valid:
                raise TrialStop("UNEXPECTED_TERMINAL:"+pack(terminal))
            code=0
        except TrialStop as exc:
            print(str(exc),file=sys.stderr,flush=True)
            code={"DISCOVERY_TIMEOUT":21,"PREFLIGHT_BEFORE_SEND_FAILURE":22,"RESULT_TIMEOUT":23}.get(str(exc),24)
        finally:
            valid_before=context.ok()
            if executor is not None:
                if node is not None:
                    executor.remove_node(node)
                executor_ok=executor.shutdown(timeout_sec=2)
            else:
                executor_ok=None
            if node is not None:
                node.destroy_node()
            context.try_shutdown()
            with (a.out/"client_lifecycle.json").open("x") as f:
                json.dump(dict(code=code,context_before_shutdown=valid_before,context_after_shutdown=context.ok(),
                               executor_shutdown=executor_ok,stop_signal=stop_signal),f)
    return code

if __name__=="__main__":
    raise SystemExit(main())
