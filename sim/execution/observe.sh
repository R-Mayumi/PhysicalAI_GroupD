#!/bin/bash
set -euo pipefail
standard=$1 out=$2 outer=$3
g05=$(cd -- "$(dirname -- "$0")/.." && pwd)
ip link set lo up
[[ $(readlink /proc/self/ns/net) != "$outer" && $(ip -o link show | awk -F': ' '{print $2}') == lo ]]
[[ -z $(ip -4 route show table main) && -z $(ip -6 route show table main) ]]
export ROS_HOME="$out/ros_home" ROS_LOG_DIR="$out/ros_logs" PYTHONDONTWRITEBYTECODE=1
mkdir -p "$ROS_HOME" "$ROS_LOG_DIR"
export SDL_VIDEODRIVER=x11 PULSE_SERVER=unix:/mnt/wslg/PulseServer SDL_AUDIODRIVER=pulseaudio
bash "$standard/tools/sim_session.sh" "$standard" "$out" viewer "$outer" > "$out/viewer.log" 2>&1 &
sim=$!
observer= owner=
cleanup() {
    touch "$out/stop.request"
    if [[ -n $observer ]]; then wait "$observer" || true; fi
    if [[ -n $owner ]]; then wait "$owner" || true; fi
    wait "$sim"
}
trap cleanup EXIT
while ! grep -q 'Viewer ready in FIXEDSTAND' "$out/viewer.log"; do
    [[ ! -e "$out/stop.request" ]] || exit 0
    kill -0 "$sim"
    sleep .15
done
source "$standard/env/ros.sh"
source "$standard/env/dds.sh" walk
unset FASTRTPS_DEFAULT_PROFILES_FILE
python3 -u "$g05/execution/observer.py" "$out" > "$out/b02-observer.log" 2>&1 &
observer=$!
v="$DFRT_G03_ROOT"
PYTHONPATH="$v:$standard/upstream/unitree_sdk2_python" \
    "$standard/envs/go2_sim/bin/python" -B "$g05/execution/owner.py" "$out/viewer.log" > "$out/owner.log" 2>&1 &
owner=$!
printf '%s\n' "$out" > "$out/view.ready"
while [[ ! -e "$out/stop.request" ]]; do
    kill -0 "$sim" "$observer" "$owner"
    sleep .15
done
wait "$observer"
wait "$owner"
