#!/bin/bash
set -euo pipefail
g05=$(cd -- "$(dirname -- "$0")/.." && pwd)
out=$1
mode=$2
standard="$DFRT_STANDARD_ROOT"
session=$(basename -- "$out")
exec 9<"$standard/.simulation/lock"
flock -n 9
test ! -e "$standard/.simulation/active"
if pgrep -x unitree_mujoco >/dev/null || pgrep -x ros2_control_node >/dev/null; then
    echo '既存SimulatorまたはControllerが稼働中' >&2
    exit 2
fi
mkdir -p "$out/scene"
cp "$g05/scene/g05_rev02.xml" "$out/scene/g05_rev02.xml"
ln -s "$standard/r9_mujoco_cpp/unitree_robots/go2/go2.xml" "$out/scene/go2.xml"
ln -s "$standard/r9_mujoco_cpp/unitree_robots/go2/assets" "$out/scene/assets"
outer=$(readlink /proc/self/ns/net)
outer_pid=$(readlink /proc/self/ns/pid)
unset OPENROUTER_API_KEY OPENAI_API_KEY UNITREE_GO2_AES_KEY ROS_DISCOVERY_SERVER
if [[ $mode == observe ]]; then
    exec unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
      /bin/bash --noprofile --norc "$g05/execution/observe.sh" "$standard" "$out" "$outer"
fi
exec unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
  /bin/bash --noprofile --norc "$g05/execution/supervisor.sh" "$standard" "$out" "$session" "$outer" "$outer_pid" g05-local-simulation
