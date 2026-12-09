#!/usr/bin/env bash
set -euo pipefail

project=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
root=$(realpath -e "${GO2_STANDARD_ROOT:-$HOME/DTEAM_GO2_STANDARD}")
python="$root/envs/go2_sim/bin/python"
test -x "$python"
test -x "$root/r9_mujoco_cpp/simulate_r9/build/unitree_mujoco"
mkdir -p "$root/.simulation" "$project/make_code/perception/data"
exec 9>"$root/.simulation/lock"
flock -n 9 || { echo 'シミュレーターは起動済みです。' >&2; exit 1; }
test ! -e "$root/.simulation/active"

out=$(mktemp -d "$project/make_code/perception/data/owner-call-sim.XXXXXXXX")
mkdir "$out/simulator"
echo "ログ $out"
outer=$(readlink /proc/self/ns/net)
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV CONDA_PREFIX ROS_DISTRO AMENT_PREFIX_PATH COLCON_PREFIX_PATH
unset LD_LIBRARY_PATH CMAKE_PREFIX_PATH ROS_DISCOVERY_SERVER
export PATH=/usr/sbin:/usr/bin:/sbin:/bin

unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
  /bin/bash --noprofile --norc -s -- "$project" "$root" "$python" "$out" "$outer" <<'ISOLATED'
set -euo pipefail
project=$1 root=$2 python=$3 out=$4 outer=$5
ip link set lo up
test "$(readlink /proc/self/ns/net)" != "$outer"
test "$(ip -o link show | awk -F': ' '{print $2}')" = lo
test -z "$(ip -4 route show table main)"
test -z "$(ip -6 route show table main)"
export PYGAME_HIDE_SUPPORT_PROMPT=1
if [[ -S /mnt/wslg/PulseServer ]]; then
    export SDL_AUDIODRIVER="${SDL_AUDIODRIVER:-pulseaudio}"
fi

sim_log="$out/simulator/session.log"
/bin/bash "$root/tools/sim_session.sh" "$root" "$out/simulator" viewer "$outer" > "$sim_log" 2>&1 &
sim_pid=$!
PYTHONPATH="$project:$project/vendor/unitree_sdk2_python" \
    "$python" -B "$project/tools/owner_call_sim.py" "$sim_log" > "$out/keyboard.log" 2>&1 &
ui_pid=$!

cleanup() {
    touch "$out/simulator/stop.request"
    kill -TERM "$ui_pid" 2>/dev/null || true
    wait "$ui_pid" 2>/dev/null || true
    wait "$sim_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM
rc=0
wait -n -p finished "$sim_pid" "$ui_pid" || rc=$?
if [[ $finished == "$sim_pid" ]]; then
    tail -n 16 "$sim_log"
    exit "$rc"
fi
if (( rc != 0 )); then
    tail -n 16 "$out/keyboard.log"
fi
exit "$rc"
ISOLATED
