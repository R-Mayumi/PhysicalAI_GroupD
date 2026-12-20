#!/bin/bash
# Startup and cleanup derived from fixed tools/sim_session.sh.
set -Eeuo pipefail
set -C
root=$1 out=$2 session=$3 outer=$4 outer_pid=$5 mode=$6
[[ $mode == g05-local-simulation ]]
g05=$(cd -- "$(dirname -- "$0")/.." && pwd -P)
project="$DFRT_B03_ROOT"
e="$project/L05"
impl="$e/implementation"
[[ $(realpath -e "$out") == "$out" && "$out" == "$g05/runs/$session" && -d "$out" ]]
[[ $(readlink /proc/self/ns/pid) != "$outer_pid" ]]
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH CMAKE_PREFIX_PATH LD_LIBRARY_PATH ROS_DISTRO

export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
ip link set lo up
[[ $(readlink /proc/self/ns/net) != "$outer" ]]
[[ $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show table main) && -z $(ip -6 route show table main) ]]
{
  printf 'outer=%s\ninner=%s\n' "$outer" "$(readlink /proc/self/ns/net)"
  printf 'outer_pid=%s\ninner_pid=%s\n' "$outer_pid" "$(readlink /proc/self/ns/pid)"
  ip -br link
  ip -br addr
  ip -4 route show table main
  ip -6 route show table main
} > "$out/namespace.log"
export ROS_HOME="$out/ros_home" ROS_LOG_DIR="$out/ros_logs"
export TMPDIR="$out/tmp"
mkdir -p "$ROS_HOME" "$ROS_LOG_DIR" "$TMPDIR"
unset CYCLONEDDS_URI ROS_DISCOVERY_SERVER FASTRTPS_DEFAULT_PROFILES_FILE FASTDDS_DEFAULT_PROFILES_FILE
source "$root/env/ros.sh"
source "$root/env/dds.sh" walk
# The frozen walking run uses the Humble local-only Fast DDS defaults.
# The only NIC in this namespace has already been verified as lo.
unset FASTRTPS_DEFAULT_PROFILES_FILE
ctl="$root/upstream/r9_mujoco_controller_candidate"
sim="$root/r9_mujoco_cpp"
freeze="$ctl/R9_FREEZE/scripts"
set +u
source "$ctl/install_r9/local_setup.bash"
set -u
export LD_LIBRARY_PATH="$root/r9_sdk2/lib:${LD_LIBRARY_PATH:-}"
[[ $ROS_DOMAIN_ID == 1 && $ROS_LOCALHOST_ONLY == 1 && $RMW_IMPLEMENTATION == rmw_fastrtps_cpp ]]
printf '%s\n' "$RMW_IMPLEMENTATION $ROS_DOMAIN_ID $ROS_LOCALHOST_ONLY ${FASTRTPS_DEFAULT_PROFILES_FILE:-builtin-localhost}" > "$out/profile.log"
grep -Eq '^domain_id: 1([[:space:]]|$)' "$sim/simulate_r9/config.yaml"
grep -Eq '^interface: "lo"([[:space:]]|$)' "$sim/simulate_r9/config.yaml"
grep -Eq '^use_joystick: 0([[:space:]]|$)' "$sim/simulate_r9/config.yaml"
sim_pid= launch_pid= capture_pid= trace_pid= drive_pid= adapter_pid= client_pid=
probe_pids=()
sim_isolated_profile=1
publish() {
  timeout -k 2s 12s ros2 topic pub /control_input control_input_msgs/msg/Inputs "{command: $1}" --once --keep-alive 1 -w "${2:-1}"
}
source "$impl/lifecycle.sh"
trap finish EXIT
trap 'printf "Failed command at %s: %s\n" "$LINENO" "$BASH_COMMAND" >&2' ERR
trap 'touch "$out/stop.request"; exit 130' INT TERM
await_log() {
  local pattern=$1 file=$2
  for _ in $(seq 1 150); do
    [[ ! -e $out/stop.request ]] || exit 130
    if [[ -n $sim_pid ]] && ! kill -0 "$sim_pid" 2>/dev/null; then
      printf 'Simulator exited before readiness.\n' >&2; return 1
    fi
    if [[ -n $launch_pid ]] && ! kill -0 "$launch_pid" 2>/dev/null; then
      printf 'Controller launch exited before readiness.\n' >&2; return 1
    fi
    if grep -qiE "$pattern" "$file"; then return; fi
    sleep .1
  done
  printf 'Expected log pattern missing: %s\n' "$pattern" >&2
  return 1
}
python3 -u "$root/tools/sim_capture.py" "$out/dds.pcap" > "$out/capture.log" 2>&1 &
capture_pid=$!
await_log 'listening on lo' "$out/capture.log"
(
  cd "$sim/simulate_r9/build"
  exec env --default-signal=INT,QUIT,TERM setsid ./unitree_mujoco -r go2 -s "$out/scene/g05_rev02.xml"
) > "$out/simulator.log" 2>&1 &
sim_pid=$!
sleep 2
kill -0 "$sim_pid"
env --default-signal=INT,QUIT,TERM setsid ros2 launch "$sim/r9_c10_hardware_only.launch.py" > "$out/controller.log" 2>&1 &
launch_pid=$!
printf 'simulator=%s\nlaunch=%s\ncapture=%s\n' "$sim_pid" "$launch_pid" "$capture_pid" > "$out/owned_pids.log"
await_log 'network_interface: lo, domain: 1' "$out/controller.log"
for name in joint_state_broadcaster unitree_guide_controller; do
  [[ ! -e $out/stop.request ]] || exit 130
  timeout -k 3s 25s ros2 run controller_manager spawner "$name" --controller-manager /controller_manager >> "$out/spawner.log" 2>&1
done
controllers_rc=0
timeout -k 2s 10s python3 "$impl/list_controllers.py" > "$out/controllers.txt" 2> "$out/controllers.stderr" || controllers_rc=$?
printf '%s\n' "$controllers_rc" > "$out/controllers.exit"
bash "$impl/controller_check.sh" "$out/controllers.txt" "$controllers_rc"
ss -H -uapn > "$out/sockets_before_motion.txt"
[[ -s $out/sockets_before_motion.txt ]]
grep -Eq '127\.0\.0\.1:76[0-9][0-9]' "$out/sockets_before_motion.txt"
{
  ros2 interface show control_input_msgs/msg/Inputs
  ros2 interface show control_msgs/msg/DynamicJointState
} > "$out/interfaces.txt" 2>&1
timeout -k 2s 22s python3 -u "$root/tools/sim_interface_probe.py" "$out/interfaces.txt"
[[ ! -e $out/stop.request ]] || exit 130
python3 -u "$impl/record.py" "$freeze/r9_d11_trace.py" "$out/motion_trace.csv" 110 > "$out/trace.log" 2>&1 &
trace_pid=$!
await_log 'RECORDER READY' "$out/trace.log"
[[ ! -e $out/stop.request ]] || exit 130
publish 2 2 > "$out/standing_commands.log" 2>&1
await_log 'passive to fixed down' "$out/controller.log"
sleep 3
[[ ! -e $out/stop.request ]] || exit 130
publish 2 2 >> "$out/standing_commands.log" 2>&1
await_log 'fixed down to fixed stand' "$out/controller.log"
sleep 2
python3 -u "$freeze/r9_d5_monitor.py" > "$out/standing_test.log" 2>&1
python3 - "$out/standing_test.log" <<'PY'
from pathlib import Path
import re, sys
text = Path(sys.argv[1]).read_text()
assert "DATA PASS" in text
for item in ("Z_RANGE_LAST_3S", "XY_DRIFT_LAST_3S"):
    match = re.search(item + r" = ([0-9.]+)", text)
    assert match and float(match[1]) <= 0.005, (item, match[1] if match else None)
PY
ps -p "$sim_pid,$launch_pid" -o pid,ppid,%cpu,rss,etimes,args > "$out/performance.txt"
ps -eo pid,ppid,%cpu,rss,etimes,args | grep '[r]os2_control_node' >> "$out/performance.txt"
free -b >> "$out/performance.txt"
export PYTHONPATH="$g05/execution:$impl:$project:$project/nonmotion/src:$project/nonmotion/tests:$PYTHONPATH"
python="$root/envs/go2_contract/bin/python"
"$python" -c 'from executors import isolation; import sys; print(isolation(*sys.argv[1:]))' "$outer" "$outer_pid"
python3 -u "$g05/execution/observe_trial.py" "$out" "$session" "$sim_pid" "$launch_pid" "$trace_pid" \
  "$out/scene/g05_rev02.xml" > "$out/monitor.log" 2>&1 &
monitor_pid=$!
probe_pids+=("$monitor_pid")
for _ in $(seq 1 140); do
  [[ ! -e $out/monitor.abort ]]
  kill -0 "$monitor_pid"
  [[ ! -s $out/initial_wait.json ]] || break
  sleep .075
done
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["pass_"] is True' "$out/initial_wait.json"
python3 -u "$g05/execution/observer.py" "$out" > "$out/b02-observer.log" 2>&1 &
observer_pid=$!
probe_pids+=("$observer_pid")
for _ in $(seq 1 100); do
  kill -0 "$observer_pid" "$monitor_pid"
  [[ ! -e $out/monitor.abort ]]
  [[ ! -s $out/snapshot.json ]] || break
  sleep .05
done
[[ -s $out/snapshot.json ]]
export SDL_VIDEODRIVER=x11 PULSE_SERVER=unix:/mnt/wslg/PulseServer
export PYGAME_HIDE_SUPPORT_PROMPT=1
if [[ -S /mnt/wslg/PulseServer ]]; then export SDL_AUDIODRIVER=pulseaudio; fi
printf '%s\n' 'Viewer ready in FIXEDSTAND' > "$out/owner-ready.log"
v="$DFRT_G03_ROOT"
PYTHONPATH="$v:$root/upstream/unitree_sdk2_python" "$root/envs/go2_sim/bin/python" -B "$g05/execution/owner.py" "$out/owner-ready.log" > "$out/owner.log" 2>&1 &
owner_pid=$!
probe_pids+=("$owner_pid")
printf '%s\n' "$session" > "$out/live.ready"
while [[ ! -e "$out/proposal.json" && ! -e "$out/stop.request" ]]; do
  [[ ! -e "$out/monitor.abort" ]]
  kill -0 "$observer_pid" "$monitor_pid" "$trace_pid"
  sleep .05
done
[[ ! -e "$out/stop.request" ]] || exit 0
python3 - "$out" "$session" <<'PY'
import json
from pathlib import Path
import sys
import time
out, session = Path(sys.argv[1]), sys.argv[2]
proposal = json.loads((out/"proposal.json").read_text())
assert proposal == {"session_id":session, "skill_id":"FORWARD_050"}
with (out/"authorization.json").open("x") as f:
    json.dump(dict(session=session,skill="FORWARD_050",request_ids=[session+":fixed"]),f)
with (out/"authorization_prepared.json").open("x") as f:
    json.dump(dict(wall_ns=time.time_ns(),mono_ns=time.monotonic_ns()),f)
PY
"$python" -u "$g05/execution/ros_node.py" --run "$out" --outer-net "$outer" --outer-pid "$outer_pid" \
  --executor physical --observations "$out" > "$out/adapter.log" 2>&1 &
adapter_pid=$!
for _ in $(seq 1 120); do
  [[ ! -e $out/monitor.abort ]]
  kill -0 "$adapter_pid" "$monitor_pid" || exit 1
  [[ ! -s $out/adapter.ready ]] || break
  sleep .05
done
[[ -s $out/adapter.ready ]]
"$python" -u "$g05/execution/client.py" "$out" "$session" "$outer" "$outer_pid" --mode physical --mailbox "$out" > "$out/client.log" 2>&1 &
client_pid=$!
for _ in $(seq 1 140); do
  kill -0 "$client_pid" "$observer_pid" "$monitor_pid"
  [[ ! -e $out/monitor.abort ]]
  [[ ! -s $out/client_discovery.json ]] || break
  sleep .04
done
[[ -s $out/client_discovery.json ]]
"$python" -B "$g05/execution/preflight.py" "$out" "$session" before
client_status=0
wait "$client_pid" || client_status=$?
client_pid=
printf '%s\n' "$client_status" > "$out/client.exit"
if [[ $client_status == 0 ]]; then
  "$python" -B "$g05/execution/preflight.py" "$out" "$session" after || printf '%s\n' 'post-observation validation failed' > "$out/after-check.failed"
fi
while [[ ! -e "$out/stop.request" && ! -e "$out/monitor.abort" ]] && kill -0 "$trace_pid" "$observer_pid" "$monitor_pid" 2>/dev/null; do sleep .15; done
[[ $client_status == 0 ]]
[[ ! -e "$out/monitor.abort" ]]
grep -i 'Switched from' "$out/controller.log" > "$out/fsm.log"
date -Is > "$out/workload_end.txt"
