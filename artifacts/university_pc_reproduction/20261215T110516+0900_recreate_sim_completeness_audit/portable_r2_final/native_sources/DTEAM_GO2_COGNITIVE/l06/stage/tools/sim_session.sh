#!/usr/bin/env bash
set -Eeuo pipefail
source "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/scripts/native_env.sh"
root=$1 out=$2 mode=$3 outer=$4
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
ip link set lo up
[[ $(readlink /proc/self/ns/net) != "$outer" ]]
[[ $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show default) && -z $(ip -6 route show default) ]]
{
  printf 'outer=%s\ninner=%s\n' "$outer" "$(readlink /proc/self/ns/net)"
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
grep -Eq '^domain_id: 1([[:space:]]|$)' "$sim/observe/config.yaml"
grep -Eq '^interface: "lo"([[:space:]]|$)' "$sim/observe/config.yaml"
grep -Eq '^use_joystick: 0([[:space:]]|$)' "$sim/observe/config.yaml"
sim_pid= launch_pid= capture_pid= trace_pid= drive_pid=
probe_pids=()
reap() {
  local pid=$1 sig=$2 target
  [[ -n $pid ]] || return 0
  target=$pid
  if [[ ${3:-} == group ]]; then target="-$pid"; fi
  if kill -0 -- "$target" 2>/dev/null; then
    printf 'Signal %s target %s\n' "$sig" "$target" >> "$out/process_cleanup.log"
    kill "-$sig" -- "$target" 2>/dev/null || true
    for _ in $(seq 1 60); do
      if [[ $target == -* ]]; then
        if ! ps -eo pgid=,stat= | awk -v group="$pid" '$1==group && $2!~/^Z/ {live=1} END {exit !live}'; then break; fi
      elif ! kill -0 -- "$target" 2>/dev/null; then break; fi
      sleep .1
    done
    if [[ $target == -* ]] && ps -eo pgid=,stat= | awk -v group="$pid" '$1==group && $2!~/^Z/ {live=1} END {exit !live}'; then
      kill -KILL -- "$target" 2>/dev/null || true
      printf 'PID %s forced exit\n' "$pid" >> "$out/process_cleanup.log"
    elif [[ $target != -* ]] && kill -0 -- "$target" 2>/dev/null; then
      kill -KILL -- "$target" 2>/dev/null || true
    fi
  fi
  local code=0
  wait "$pid" 2>/dev/null || code=$?
  printf 'PID %s exit=%s\n' "$pid" "$code" >> "$out/process_cleanup.log"
}
publish() {
  timeout -k 2s 12s ros2 topic pub /control_input control_input_msgs/msg/Inputs "{command: $1}" --once --keep-alive 1 -w "${2:-1}"
}
finish() {
  local rc=$?
  trap - EXIT
  set +e
  if [[ -n $drive_pid ]]; then reap "$drive_pid" INT; fi
  if [[ -n $launch_pid ]] && grep -i 'Switched from' "$out/controller.log" | tail -1 | grep -qi 'to trotting'; then
    publish 0 >> "$out/process_cleanup.log" 2>&1 || rc=1
    publish 2 >> "$out/process_cleanup.log" 2>&1 || rc=1
    sleep 0.3
    publish 0 >> "$out/process_cleanup.log" 2>&1 || rc=1
    if grep -qi 'trotting to fixed stand' "$out/controller.log"; then
      printf 'Observed FIXEDSTAND after abnormal cleanup; holding state recording for 2 seconds.\n' >> "$out/process_cleanup.log"
      sleep 2
    else
      printf 'FIXEDSTAND after abnormal cleanup could not be confirmed.\n' >> "$out/process_cleanup.log"
      rc=1
    fi
  fi
  for probe_pid in "${probe_pids[@]}"; do reap "$probe_pid" TERM; done
  reap "$trace_pid" TERM
  if [[ -n $launch_pid ]]; then reap "$launch_pid" TERM group; fi
  if [[ -n $sim_pid ]]; then
    if [[ -r /proc/$sim_pid/status ]]; then grep -E "^Sig(Blk|Ign|Cgt):" "/proc/$sim_pid/status" >> "$out/process_cleanup.log"; fi
    reap "$sim_pid" TERM group
  fi
  ros2 daemon stop >> "$out/process_cleanup.log" 2>&1
  reap "$capture_pid" TERM
  ss -H -uapn > "$out/remaining_udp.log"
  if [[ -s $out/remaining_udp.log ]]; then rc=1; fi
  ps -eo pid,ppid,args > "$out/remaining_processes.log"
  printf '%s\n' "$rc" > "$out/status.exit"
  exit "$rc"
}
trap finish EXIT
trap 'printf "Failed command at %s: %s\n" "$LINENO" "$BASH_COMMAND" >&2' ERR
trap 'touch "$out/stop.request"' INT TERM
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
  cd "$sim/observe/build"
  exec env --default-signal=INT,QUIT,TERM setsid ./unitree_mujoco -r go2 -s l01.xml
) > "$out/simulator.log" 2>&1 &
sim_pid=$!
sleep 2
kill -0 "$sim_pid"
setsid ros2 launch "$sim/r9_c10_hardware_only.launch.py" > "$out/controller.log" 2>&1 &
launch_pid=$!
printf 'simulator=%s\nlaunch=%s\ncapture=%s\n' "$sim_pid" "$launch_pid" "$capture_pid" > "$out/owned_pids.log"
await_log 'network_interface: lo, domain: 1' "$out/controller.log"
for name in joint_state_broadcaster unitree_guide_controller; do
  [[ ! -e $out/stop.request ]] || exit 130
  timeout -k 3s 25s ros2 run controller_manager spawner "$name" --controller-manager /controller_manager >> "$out/spawner.log" 2>&1
done
timeout -k 2s 10s ros2 control list_controllers > "$out/controllers.txt"
grep -Eq 'joint_state_broadcaster.*active' "$out/controllers.txt"
grep -Eq 'unitree_guide_controller.*active' "$out/controllers.txt"
ss -H -uapn > "$out/sockets_before_motion.txt"
[[ -s $out/sockets_before_motion.txt ]]
grep -Eq '127\.0\.0\.1:76[0-9][0-9]' "$out/sockets_before_motion.txt"
{
  ros2 interface show control_input_msgs/msg/Inputs
  ros2 interface show control_msgs/msg/DynamicJointState
} > "$out/interfaces.txt" 2>&1
timeout -k 2s 22s python3 -u "$root/tools/sim_interface_probe.py" "$out/interfaces.txt"
[[ ! -e $out/stop.request ]] || exit 130
python3 -u "$root/tools/l02_trace.py" "$out/motion_trace.csv" 490 > "$out/trace.log" 2>&1 &
trace_pid=$!
await_log 'RECORDER READY' "$out/trace.log"
if [[ ${S07_R1_OBSERVE:-0} == 1 && $mode == --verify ]]; then
  python3 "$root/tools/r1_observe.py" ros "$out" > "$out/r1_ros.log" 2>&1 &
  probe_pids+=("$!")
  env -u PYTHONPATH -u LD_LIBRARY_PATH CYCLONEDDS_URI="$root/env/cyclonedds-loopback.xml" \
    "$root/envs/go2_sim/bin/python" "$root/tools/r1_observe.py" sdk "$out" > "$out/r1_sdk.log" 2>&1 &
  probe_pids+=("$!")
  python3 "$root/tools/r1_observe.py" system "$out" > "$out/r1_system.log" 2>&1 &
  probe_pids+=("$!")
fi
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
"$L06_STANDARD/envs/go2_contract/bin/python" -u "$L06_CODE/live.py" "$out" "$L06_BRIDGE" "$L06_STANDARD" "$mode" "$sim_pid" "$launch_pid" "$trace_pid"
grep -i 'Switched from' "$out/controller.log" > "$out/fsm.log"
date -Is > "$out/workload_end.txt"
