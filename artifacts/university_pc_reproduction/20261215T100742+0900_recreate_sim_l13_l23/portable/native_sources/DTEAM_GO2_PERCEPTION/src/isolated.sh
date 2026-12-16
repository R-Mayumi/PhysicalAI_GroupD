#!/bin/bash
set -Eeuo pipefail
source "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/scripts/native_env.sh"
w=$1 s=$2 c=$3 out=$4 outer=$5
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 LC_ALL=C.UTF-8
unset ROS_HOME ROS_LOG_DIR AMENT_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH CMAKE_PREFIX_PATH LD_LIBRARY_PATH ROS_DISTRO
export ROS_HOME="$out/ros_home" ROS_LOG_DIR="$out/ros_logs"
mkdir -p "$out"/{sensor,coverage,world_updates,ros_home,ros_logs}
ip link set lo up
[[ "$(readlink /proc/self/ns/net)" != "$outer" && $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show default) && -z $(ip -6 route show default) ]]
{
 printf 'host=%s\nisolated=%s\n' "$outer" "$(readlink /proc/self/ns/net)"
 ip -br link
 ip -br address
 ip -4 route show
 ip -6 route show
} > "$out/namespace.log"
source "$s/env/ros.sh"
source "$s/env/dds.sh" walk
[[ $ROS_DOMAIN_ID == 1 && $ROS_LOCALHOST_ONLY == 1 && $RMW_IMPLEMENTATION == rmw_fastrtps_cpp ]]
printf '%s %s %s\n' "$ROS_DOMAIN_ID" "$ROS_LOCALHOST_ONLY" "$RMW_IMPLEMENTATION" > "$out/profile.log"
pids=()
cleanup() {
 rc=$?
 trap - EXIT
 set +e
 for pid in "${pids[@]}"; do kill -TERM "$pid" 2>/dev/null; done
 for pid in "${pids[@]}"; do
  for _ in $(seq 1 40); do kill -0 "$pid" 2>/dev/null || break; sleep .05; done
  if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid" 2>/dev/null; fi
  status=0
  wait "$pid" || status=$?
  printf '%s %s\n' "$pid" "$status" >> "$out/cleanup.log"
 done
 ss -H -uapn > "$out/remaining_udp.log"
 ps -eo pid,ppid,args > "$out/remaining_processes.log"
 [[ ! -s $out/remaining_udp.log ]] || rc=1
 printf '%s\n' "$rc" > "$out/supervisor.exit"
 exit "$rc"
}
trap cleanup EXIT
trap 'touch "$out/stop.request"' INT TERM
python3 -u "$s/tools/sim_capture.py" "$out/dds.pcap" > "$out/capture.log" 2>&1 & pids+=("$!")
env -u PYTHONPATH -u LD_LIBRARY_PATH MUJOCO_GL=glfw \
 "$s/envs/go2_sim/bin/python" -u "$w/src/simulator.py" "$w" "$out" > "$out/sim.log" 2>&1 & sim=$!; pids+=("$sim")
schema=$(printf '%s\n' "$s/contracts/"*.json)
for role in subscriber publisher; do
 "$s/envs/go2_contract/bin/python" -u "$w/src/transport.py" "$out" "$schema" "$role" > "$out/$role.log" 2>&1 &
 pids+=("$!")
done
for _ in $(seq 1 160); do
 [[ ! -e $out/stop.request ]] || exit 130
 for pid in "${pids[@]}"; do kill -0 "$pid"; done
 if [[ -f $out/sim.ready && -f $out/topic_graph.json && -f $out/publisher.ready ]]; then break; fi
 sleep .10
done
[[ -f $out/sim.ready && -f $out/topic_graph.json && -f $out/publisher.ready ]]
ss -H -uapn > "$out/active_udp.log"
python3 -u "$w/src/planner.py" "$out" "$out/bridge" "$c"
for pid in "$sim" "${pids[2]}" "${pids[3]}"; do wait "$pid"; done
