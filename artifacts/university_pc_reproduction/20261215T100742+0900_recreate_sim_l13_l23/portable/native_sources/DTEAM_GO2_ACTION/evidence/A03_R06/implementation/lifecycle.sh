# Each command below records kernel process exit and stage ownership.
process_alive() {
  local p=$1 state
  state=$(ps -p "$p" -o stat= 2>/dev/null) || return 1
  [[ -n $state && $state != Z* && $state != X* ]]
}
record_stage() {
  printf '%s %s\n' "$(date +%s%N)" "$*" >> "$out/process_cleanup.log"
}
owned_stop() {
  local name=$1 p=$2 sig=$3 expect=$4 forced=0 code=0
  [[ -n $p ]] || return 0
  if [[ $sig != NONE ]] && process_alive "$p"; then
    record_stage "$name pid=$p signal=$sig"
    kill "-$sig" "$p" || true
  fi
  for _ in $(seq 1 100); do
    process_alive "$p" || break
    sleep .06
  done
  if process_alive "$p"; then
    forced=1
    record_stage "$name pid=$p signal=KILL"
    kill -KILL "$p" || true
  fi
  wait "$p" || code=$?
  record_stage "$name pid=$p exit=$code allowed=$expect forced=$forced"
  [[ $forced == 0 && $code == "$expect" ]]
}
finish() {
  local work_rc=$? clean_rc=0
  trap - EXIT
  set +e
  # Stop accepting work. The frozen Adapter drains its owned worker on close.
  touch "$out/stop.request"
  record_stage "acceptance_closed work_exit=$work_rc"
  owned_stop client "$client_pid" TERM 0 || clean_rc=1
  owned_stop adapter "$adapter_pid" NONE 0 || clean_rc=1
  if [[ -n $launch_pid ]] && grep -i 'Switched from' "$out/controller.log" | tail -1 | grep -qi 'to trotting'; then
    publish 0 >> "$out/process_cleanup.log" 2>&1 || clean_rc=1
    publish 2 >> "$out/process_cleanup.log" 2>&1 || clean_rc=1
    sleep .3
    publish 0 >> "$out/process_cleanup.log" 2>&1 || clean_rc=1
    record_stage "neutral_and_stand_requested; physical stop unverified by teardown"
  fi
  for probe_pid in "${probe_pids[@]}"; do
    owned_stop monitor "$probe_pid" NONE 0 || clean_rc=1
  done
  owned_stop recorder "$trace_pid" TERM 0 || clean_rc=1
  if [[ -n $trace_pid ]]; then
    grep -q 'RECORDER COOPERATIVE STOP: stream flushed; Context closed' "$out/trace.log" || clean_rc=1
  fi
  # Let ROS launch send signals to its own children; keep Simulator's DDS peer alive.
  owned_stop controller_launch "$launch_pid" INT 0 || clean_rc=1
  if [[ -n $launch_pid ]]; then
    grep -Eq 'ros2_control_node.*process has finished cleanly' "$out/controller.log" || clean_rc=1
    if grep -Eiq 'assertion.*failed|assert.*failed|process has died|aborted \(signal' "$out/controller.log"; then clean_rc=1; fi
  fi
  owned_stop simulator "$sim_pid" TERM 143 || clean_rc=1
  owned_stop capture "$capture_pid" TERM 0 || clean_rc=1
  ss -H -uapn > "$out/remaining_udp.log"
  if [[ -s $out/remaining_udp.log ]]; then clean_rc=1; fi
  ps -eo pid,ppid,args > "$out/remaining_processes.log"
  if [[ $(wc -l < "$out/remaining_processes.log") != 3 ]]; then clean_rc=1; fi
  printf '%s\n' "$clean_rc" > "$out/cleanup.exit"
  printf '%s\n' "$work_rc" > "$out/workload.exit"
  local status=$work_rc
  if [[ $clean_rc != 0 ]]; then status=1; fi
  printf '%s\n' "$status" > "$out/status.exit"
  exit "$status"
}
