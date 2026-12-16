#!/bin/bash
set -Eeuo pipefail
set -C
source "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/scripts/native_env.sh"
w="/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/workspaces/DTEAM_GO2_ACTION"
s="/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD"
e="$RECREATE_ROOT/evidence/L21"
out="$e/$P01_RUN"
i="$w/evidence/A03_R04/implementation"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 LC_ALL=C.UTF-8
[[ $P01_RUN =~ ^p01-[0-9]+$ ]]
if [[ $# == 0 ]]; then
 mkdir "$out"
 printf '%s\n' "$out" > "$e/$P01_RUN.path"
 rc=0
 timeout --foreground -k 10s 55s unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
   /bin/bash --noprofile --norc "$0" "$(readlink /proc/self/ns/net)" "$(readlink /proc/self/ns/pid)" > "$out/session.log" 2>&1 || rc=$?
 printf '%s\n' "$rc" > "$out/outer.exit"
 if [[ -s $out/namespace.log ]]; then
   read -r inner_net inner_pid < "$out/namespace.log"
   ps -eo pid=,ppid=,netns=,pidns=,args= | awk -v n="$inner_net" -v p="$inner_pid" '$3==n || $4==p' > "$out/host_residual.log"
 fi
 exit "$rc"
fi
[[ $(realpath -e "$out") == "$out" ]]
outer_net=$1 outer_pid=$2
ip link set lo up
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH CMAKE_PREFIX_PATH LD_LIBRARY_PATH ROS_DISTRO
export ROS_HOME="$out/ros_home" ROS_LOG_DIR="$out/ros_logs"
mkdir "$ROS_HOME" "$ROS_LOG_DIR"
source "$s/env/ros.sh"
source "$s/env/dds.sh" walk
unset FASTRTPS_DEFAULT_PROFILES_FILE
export PYTHONPATH="$w/src:$w/tests:$PYTHONPATH"
python="$s/envs/go2_contract/bin/python"
"$python" - "$outer_net" "$outer_pid" <<'PY' > "$out/runtime_apis.log"
from executors import isolation
from ros_node import rclpy
from rclpy.node import Node
from rclpy.subscription import Subscription
from rclpy.publisher import Publisher
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
import inspect,sys,os
api={Node:("count_publishers","get_publishers_info_by_topic","get_subscriptions_info_by_topic","destroy_node","create_publisher","create_subscription"),
     Publisher:("get_subscription_count","publish"),Context:("ok","try_shutdown","shutdown"),
     SingleThreadedExecutor:("add_node","remove_node","spin_once","shutdown")}
from ros_node import qos
from rclpy.qos import qos_check_compatible, ReliabilityPolicy, LivelinessPolicy
a=qos(); b=qos()
for label in ("configured","explicit","incompatible"):
    if label=="explicit":
        a.liveliness=b.liveliness=LivelinessPolicy.AUTOMATIC
    if label=="incompatible":
        a.reliability=ReliabilityPolicy.BEST_EFFORT
    result=qos_check_compatible(a,b)
    status,reason=result
    print("QOS",label,type(result).__name__,status.name,repr(reason))
assert not hasattr(Subscription,"get_publisher_count")
print("Subscription.get_publisher_count=False")
print(rclpy.__file__)
from ros_node import qos
from rclpy.qos import qos_check_compatible
from rclpy.qos import ReliabilityPolicy
p=qos(); q=qos()
for label,offered,requested in (("configured",p,q),("compatible_explicit",p,q),("reliability_incompatible",q,p)):
    if label=="compatible_explicit":
        from rclpy.qos import LivelinessPolicy
        p.liveliness=q.liveliness=LivelinessPolicy.AUTOMATIC
    elif label=="reliability_incompatible":
        q.reliability=ReliabilityPolicy.BEST_EFFORT
    status,reason=qos_check_compatible(offered,requested)
    print(label,status.name,repr(reason))
for cls,names in api.items():
    for name in names:
        print(f"{cls.__name__}.{name}",inspect.signature(getattr(cls,name)))
net,pid=isolation(*sys.argv[1:])
print(net,pid,"Domain",os.environ["ROS_DOMAIN_ID"],"localhost",os.environ["ROS_LOCALHOST_ONLY"])
PY
printf '%s %s\n' "$(stat -Lc '%i' /proc/self/ns/net)" "$(stat -Lc '%i' /proc/self/ns/pid)" > "$out/namespace.log"
cap= peer=
finish() {
  rc=$?
  trap - EXIT
  set +e
  if [[ -n $peer ]]; then kill -TERM "$peer"; wait "$peer"; fi
  if [[ -n $cap ]]; then
    kill -TERM "$cap"
    wait "$cap" || rc=1
  fi
  ss -H -uapn > "$out/remaining_udp.log"
  ps -eo pid,ppid,args > "$out/remaining_processes.log"
  [[ ! -s $out/remaining_udp.log ]] || rc=1
  printf '%s\n' "$rc" > "$out/inner.exit"
  exit "$rc"
}
trap finish EXIT
trap 'exit 130' INT TERM
python3 -u "$s/tools/sim_capture.py" "$out/dds.pcap" > "$out/capture.log" 2>&1 &
cap=$!
for _ in $(seq 1 80); do
  grep -q 'listening on lo' "$out/capture.log" && break
  kill -0 "$cap"
  sleep .05
done
grep -q 'listening on lo' "$out/capture.log"
run_case() {
  local name=$1 mode=$2 expected=$3 flag=$4 target="$out/$1" actual=0
  mkdir "$target"
  if [[ "$mode" == fixture ]]; then
    "$python" - "$target" "$outer_net" "$outer_pid" <<'PYINNER'
import json,sys,time,os
from pathlib import Path
p=Path(sys.argv[1])
session="p01-normal"
(p/"authorization.json").write_text(json.dumps(dict(session=session,skill="FORWARD_050",request_ids=[session+":fixed"])))
(p/"fixture.release").touch()
PYINNER
    "$python" "$w/src/ros_node.py" --run "$target" --outer-net "$outer_net" --outer-pid "$outer_pid" --executor fixture > "$target/peer.log" 2>&1 &
    peer=$!
    for _ in $(seq 1 100); do
      kill -0 "$peer"
      [[ ! -s $target/adapter.ready ]] || break
      sleep .04
    done
    "$python" - "$target" <<'PYINNER'
import json,sys,time,os
from pathlib import Path
p=Path(sys.argv[1])
(p/"readiness.json").write_text(json.dumps(dict(session="p01-normal",netns=os.readlink("/proc/self/ns/net"),
 simulator_ready=True,controller_ready=True,observation_valid=True,scene_verified=True,corridor_clear=True,
 standing=True,stationary=True,prior_abnormal=False,stop_pending=False,monotonic_ns=time.monotonic_ns(),
 timestamp_ns=time.time_ns(),origin="non_motion_fixture")))
PYINNER
  elif [[ "$mode" != absent ]]; then
    "$python" -u "$i/preflight_responder.py" "$target" "$mode" > "$target/peer.log" 2>&1 &
    peer=$!
    for _ in $(seq 1 120); do
      [[ -e $target/peer.ready ]] && break
      kill -0 "$peer"
      sleep .035
    done
    [[ -e $target/peer.ready ]]
  fi
  local -a args=()
  [[ -z $flag ]] || args+=("$flag")
  local client_mode=preflight
  [[ $mode != fixture ]] || client_mode=fixture
  "$python" -u "$i/client.py" "$target" "p01-$name" "$outer_net" "$outer_pid" --mode "$client_mode" "${args[@]}" \
    > "$target/client.log" 2>&1 || actual=$?
  printf '%s\n' "$actual" > "$target/client.exit"
  if [[ -n $peer ]]; then
    kill -TERM "$peer"
    peer_rc=0
    wait "$peer" || peer_rc=$?
    peer=
    printf '%s\n' "$peer_rc" > "$target/peer.exit"
    [[ "$peer_rc" == 0 ]]
  fi
  printf '%s expected=%s actual=%s\n' "$name" "$expected" "$actual"
  [[ "$actual" == "$expected" ]]
}
run_case normal fixture 0 ""
run_case discovery-timeout absent 21 ""
run_case before-send respond 22 --fail-before-send
run_case response-timeout silent 23 ""
