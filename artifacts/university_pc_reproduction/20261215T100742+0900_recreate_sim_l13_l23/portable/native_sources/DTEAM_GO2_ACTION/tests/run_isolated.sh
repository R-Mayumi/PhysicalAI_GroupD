#!/bin/bash
set -Eeuo pipefail
root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
source "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/scripts/native_env.sh"
std="/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 LC_ALL=C.UTF-8
if [[ $1 == outer ]]; then
  out=$(mktemp -d "$RECREATE_ROOT/evidence/L21/fixture-XXXXXXXX")
  printf '%s\n' "$out"
  timeout --foreground -k 8s 65s unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
    /bin/bash --noprofile --norc "$0" inner "$out" "$(readlink /proc/self/ns/net)" "$(readlink /proc/self/ns/pid)" > "$out/session.log" 2>&1
  exit
fi
out=$2 outer_net=$3 outer_pid=$4
ip link set lo up
{
 readlink /proc/self/ns/net
 readlink /proc/self/ns/pid
 ip -br a
 ip -4 route show
 ip -6 route show
} > "$out/namespace.log"
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH CMAKE_PREFIX_PATH LD_LIBRARY_PATH ROS_DISTRO
export ROS_HOME="$out/ros-home" ROS_LOG_DIR="$out/ros-logs"
mkdir -p "$ROS_HOME" "$ROS_LOG_DIR"
source "$std/env/ros.sh"
source "$std/env/dds.sh" walk
unset FASTRTPS_DEFAULT_PROFILES_FILE
python="$std/envs/go2_contract/bin/python"
export PYTHONPATH="$root/src:$root/tests:$PYTHONPATH"
"$python" -c 'from executors import isolation; import sys; print(isolation(*sys.argv[1:]))' "$outer_net" "$outer_pid"
pids=()
clean() {
  rc=$?
  trap - EXIT
  set +e
  for p in "${pids[@]}"; do kill -TERM "$p" 2>/dev/null; done
  for p in "${pids[@]}"; do
    for _ in $(seq 1 25); do kill -0 "$p" 2>/dev/null || break; sleep .06; done
    kill -KILL "$p" 2>/dev/null || true
    wait "$p"
  done
  ss -H -uapn > "$out/remaining_udp.log"
  ps -eo pid,ppid,args > "$out/remaining_processes.log"
  [[ ! -s $out/remaining_udp.log ]] || rc=1
  printf '%s\n' "$rc" > "$out/exit_code"
  exit "$rc"
}
trap clean EXIT
"$python" "$root/tests/non_motion.py"
python3 -u "$std/tools/sim_capture.py" "$out/dds.pcap" > "$out/capture.log" 2>&1 &
cap=$!; pids+=("$cap")
"$python" -u "$root/tests/ros_client.py" "$out" > "$out/client.log" 2>&1 &
client=$!; pids+=("$client")
for _ in $(seq 1 160); do
 [[ -s $out/authorization.json ]] && break
 kill -0 "$client"
 sleep .035
done
"$python" -u "$root/src/ros_node.py" --run "$out" --outer-net "$outer_net" --outer-pid "$outer_pid" --executor fixture > "$out/adapter.log" 2>&1 &
adapter=$!; pids+=("$adapter")
wait "$client"
wait "$adapter"
cat "$out/client.log"
