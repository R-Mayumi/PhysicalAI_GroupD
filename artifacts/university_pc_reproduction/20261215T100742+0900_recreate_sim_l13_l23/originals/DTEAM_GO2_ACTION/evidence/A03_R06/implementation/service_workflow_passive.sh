e=$w/evidence/A03_R06
[[ $(id -u) == 0 && $(realpath -e "$e") == /home/spic/DTEAM_GO2_ACTION/evidence/A03_R06 ]]
umask 022
set -C
profile=systemd-timesyncd.service
impl="$e/implementation"
export PYTHONDONTWRITEBYTECODE=1
as_user() {
 runuser -u spic -- env HOME=/home/spic USER=spic LOGNAME=spic DISPLAY="${DISPLAY:-:0}" \
  WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}" XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/mnt/wslg/runtime-dir}" \
  PYTHONDONTWRITEBYTECODE=1 "$@"
}
snapshot() {
 date -Ins
 systemctl show "$profile" -p ActiveState -p UnitFileState -p MainPID -p ActiveEnterTimestamp
 printf 'NTPSynchronized='; timedatectl show -p NTPSynchronized --value
 if [[ "${1:-normal}" != passive ]]; then timedatectl timesync-status || :; fi
 grep -H . /sys/module/hv_utils/parameters/timesync_implicit /sys/class/ptp/ptp0/clock_name /sys/devices/system/clocksource/clocksource0/current_clocksource
 journalctl -b -u "$profile" --no-pager -o short-iso-precise --lines=14 || :
}
no_sim() {
 ps -eo pid,comm | awk '$2 ~ /^(unitree_mujoco|ros2_control_no)$/ {print;n++} END{exit n>0}'
}
service_disk_settings() {
 systemctl cat "$profile"
 for file in /etc/systemd/timesyncd.conf /etc/systemd/timesyncd.conf.d/*.conf; do
  [[ ! -f $file ]] || sha256sum "$file"
 done
 printf 'state=%s\n' "$(systemctl is-enabled "$profile")"
}
initial_active=$(systemctl is-active "$profile")
initial_enabled=$(systemctl is-enabled "$profile")
[[ $initial_active == active && $initial_enabled == enabled ]]
[[ $(cat /sys/module/hv_utils/parameters/timesync_implicit) == Y ]]
snapshot > "$e/raw/service_before.log" 2>&1
service_disk_settings > "$e/raw/persistent_settings_before.log"
no_sim > "$e/raw/no_sim_before.log"
as_user "$impl/wait_probe" "$e/raw/idle_enabled_system.csv" "$e/raw/idle_enabled_steady.csv"
rc=0
as_user python3 "$impl/check_times.py" idle "$e/raw/idle_enabled_system.csv" "$e/raw/idle_enabled_steady.csv" > "$e/raw/idle_enabled_summary.json" || rc=$?
[[ $rc == 0 || $rc == 1 ]]
no_sim > "$e/raw/no_sim_at_stop.log"
owner=$$
restoration_required=1
restore() {
  local code=$? restored=0
  trap - EXIT
  trap '' INT TERM HUP
  set +e
  if [[ $restoration_required == 1 ]]; then
    sudo systemctl start systemd-timesyncd.service || restored=1
    for _ in $(seq 1 40); do
      [[ $(systemctl is-active "$profile") == "$initial_active" && $(timedatectl show -p NTPSynchronized --value) == yes ]] &&
      timedatectl timesync-status 2>/dev/null | awk '/Packet count:/ {if ($NF>0) ok=1} END{exit !ok}' && break
      sleep 1
    done
    snapshot > "$e/raw/service_restored.log" 2>&1
    service_disk_settings > "$e/raw/persistent_settings_after.log"
    cmp "$e/raw/persistent_settings_before.log" "$e/raw/persistent_settings_after.log" || restored=1
    [[ $(systemctl is-active "$profile") == "$initial_active" && $(systemctl is-enabled "$profile") == "$initial_enabled" ]] || restored=1
    [[ $(timedatectl show -p NTPSynchronized --value) == yes ]] || restored=1
  fi
  printf '%s\n' "$restored" > "$e/raw/restoration.exit"
  printf '%s\n' "$code" > "$e/raw/workflow.exit"
  if [[ $restored != 0 ]]; then exit 97; fi
  exit "$code"
}
trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
# Fallback restores the initially active service if the controlling shell disappears.
(
 trap '' HUP
 while kill -0 "$owner" 2>/dev/null; do
   [[ ! -f "$e/raw/restoration.exit" ]] || exit 0
   sleep 2
 done
 if [[ ! -f "$e/raw/restoration.exit" || $(cat "$e/raw/restoration.exit") != 0 ]]; then
   sudo systemctl start systemd-timesyncd.service
   snapshot > "$e/raw/fallback_restoration.log" 2>&1
 fi
) >/dev/null 2>&1 &
printf "%s\n" "Starting approved temporary stop after enabled baseline."
sudo systemctl stop systemd-timesyncd.service
snapshot passive > "$e/raw/service_temporarily_stopped.log" 2>&1
[[ $(systemctl show "$profile" -p ActiveState --value) == inactive ]]
[[ $(systemctl is-enabled "$profile") == enabled && $(cat /sys/module/hv_utils/parameters/timesync_implicit) == Y ]]
as_user "$impl/wait_probe" "$e/raw/idle_stopped_system.csv" "$e/raw/idle_stopped_steady.csv"
as_user python3 "$impl/check_times.py" idle "$e/raw/idle_stopped_system.csv" "$e/raw/idle_stopped_steady.csv" > "$e/raw/idle_stopped_summary.json"
no_sim > "$e/raw/no_sim_before_p02.log"
snapshot passive > "$e/raw/service_before_p02.log" 2>&1
[[ $(systemctl show "$profile" -p ActiveState --value) == inactive && $(cat /sys/module/hv_utils/parameters/timesync_implicit) == Y ]]
as_user bash -c 'printf "%s\n" PASS > "$1/P01.status"' _ "$e"
printf "%s\n" "Inactive idle window passed; launching static P02."
p02_rc=0
as_user bash "$impl/run_trial.sh" p02-01 debug || p02_rc=$?
r=$(cat "$e/trial.p02-01.path")
[[ $(realpath -e "$r") == "$r" && "$r" == "$e/debug/p02-01-"* ]]
judge_rc=0
as_user env PYTHONPATH="$w/src" "$s/envs/go2_contract/bin/python" "$impl/check_p02.py" "$r" "$s" || judge_rc=$?
clock_rc=0
as_user python3 "$impl/check_times.py" run "$r" > "$r/r06_time_summary.json" || clock_rc=$?
if [[ $p02_rc != 0 || $judge_rc != 0 || $clock_rc != 0 ]]; then
 as_user bash -c 'printf "%s\n" FAIL > "$1/P02.status"' _ "$e"
 exit 1
fi
as_user bash -c 'printf "%s\n" PASS > "$1/P02.status"' _ "$e"
snapshot passive > "$e/raw/service_before_formal.log" 2>&1
[[ $(systemctl show "$profile" -p ActiveState --value) == inactive && $(cat /sys/module/hv_utils/parameters/timesync_implicit) == Y ]]
printf "%s\n" "Static P02 passed; entering implementation freeze and formal trials."
as_user bash "$impl/freeze_and_accept.sh"

