#!/usr/bin/env bash
# Project 04 / Gate R7-H: official Unitree Go2 simulation interface verification.
# No real-robot connection. No LowCmd publishing. No permanent environment edits.
set -Eeuo pipefail

REPO="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
ROOT="$(cd -- "${REPO}/.." && pwd -P)"
# The official verification has no external interface in its network namespace.
if [[ $(ip -o link show | awk -F': ' '{print $2}') != lo ]]; then
  exec unshare --user --map-root-user --net /bin/bash --noprofile --norc -c '
    set -e
    ip link set lo up
    [[ $(ip -o link show | awk -F": " "{print \$2}") == lo ]]
    exec /bin/bash --noprofile --norc "$@"
  ' bash "${BASH_SOURCE[0]}" "$@"
fi
[[ $(ip -4 -o addr show dev lo scope host) == *"127.0.0.1/8"* ]] || {
  printf 'PREFLIGHT_FAIL: IPv4 loopback is not ready\n' >&2
  exit 1
}
SIM="${ROOT}/upstream/unitree_mujoco/simulate_python"
SDK="${REPO}/vendor/unitree_sdk2_python"
ROS_WS="${ROOT}/upstream/unitree_ros2/cyclonedds_ws"
PY="${ROOT}/envs/go2_sim/bin/python"
TESTS="${REPO}/simulation/official_verify"
OUTBASE="${ROOT}/evidence/S04/official_runs"
RUN_ID="$(date +%Y%m%d_%H%M%S)_$$"
OUT="${OUTBASE}/${RUN_ID}"
BRIDGE_PID=""
status="FAIL"

mkdir -p "$OUT"
finish() {
  local code=$?
  trap - EXIT INT TERM
  if [[ -n "$BRIDGE_PID" ]]; then
    kill "$BRIDGE_PID" 2>/dev/null || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      if ! kill -0 "$BRIDGE_PID" 2>/dev/null; then break; fi
      sleep 0.2
    done
    if kill -0 "$BRIDGE_PID" 2>/dev/null; then
      kill -KILL "$BRIDGE_PID" 2>/dev/null || true
    fi
    wait "$BRIDGE_PID" 2>/dev/null || true
  fi
  if [[ "$code" -eq 0 && "$status" == "PASS" ]]; then
    printf 'R7-H_VERIFY_PASS\n'
    printf 'PASS\n' > "$OUT/status.txt"
  else
    printf 'R7-H_VERIFY_FAIL (exit=%s)\n' "$code"
    printf 'FAIL exit=%s\n' "$code" > "$OUT/status.txt"
    if [[ -f "$OUT/bridge.log" ]]; then
      printf '%s\n' '--- bridge diagnostic ---'
      tail -n 16 "$OUT/bridge.log" || true
    fi
  fi
  printf 'Evidence: %s\n' "$OUT"
}
trap finish EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

printf '===== R7-H OFFICIAL VERIFY =====\n'
for p in "$REPO/.git" "$SIM/unitree_mujoco.py" "$SIM/unitree_sdk2py_bridge.py" \
         "$SDK/unitree_sdk2py/core/channel.py" "$ROS_WS/install/setup.bash" \
         "$PY" "$TESTS/verify_sdk.py" "$TESTS/verify_ros.py"; do
  if [[ ! -e "$p" ]]; then
    printf 'PREFLIGHT_MISSING: %s\n' "$p"
    exit 1
  fi
done
if [[ "$(git -C "${ROOT}/upstream/unitree_mujoco" rev-parse HEAD)" != '1eb6642e3f3fdfb7fb13a9794fd6a2dd93ea0e7d' ]]; then
  echo 'PREFLIGHT_FAIL: unitree_mujoco commit differs from verified version'
  exit 1
fi
if [[ "$(git -C "${ROOT}/upstream/unitree_ros2" rev-parse HEAD)" != '668d1ec5a05d1c38d3306bdca7d59f2ba3581a88' ]]; then
  echo 'PREFLIGHT_FAIL: unitree_ros2 commit differs from verified version'
  exit 1
fi
if ! PYTHONPATH="${SDK}:${SIM}" "$PY" -c 'import mujoco, cyclonedds, pygame, unitree_sdk2py' > "$OUT/preflight.log" 2>&1; then
  echo 'PREFLIGHT_FAIL: simulation Python dependencies'
  cat "$OUT/preflight.log"
  exit 1
fi
(
  printf 'timestamp=%s\n' "$(date -Is)"
  printf 'unitree_mujoco=%s\n' "$(git -C "${ROOT}/upstream/unitree_mujoco" rev-parse HEAD)"
  printf 'unitree_ros2=%s\n' "$(git -C "${ROOT}/upstream/unitree_ros2" rev-parse HEAD)"
  printf 'dteam_branch=%s\n' "$(git -C "$REPO" branch --show-current)"
  printf 'dteam_commit=%s\n' "$(git -C "$REPO" rev-parse HEAD)"
  "$PY" --version
  "$PY" -m pip show mujoco cyclonedds pygame numpy | grep -E '^(Name|Version):' || true
  printf 'DOMAIN_ID=1\nINTERFACE=lo\nLOWCMD_PUBLISH=disabled\n'
) > "$OUT/baseline.txt" 2>&1

# Official simulator starts unmodified on disk. Runpy override affects this process only.
(
  cd "$SIM"
  export PYTHONPATH="${SDK}:${SIM}"
  unset CYCLONEDDS_URI
  exec "$PY" -u -c '
import config, runpy
assert config.ROBOT == "go2" and config.DOMAIN_ID == 1 and config.INTERFACE == "lo", "Unexpected simulation config"
config.USE_JOYSTICK = 0
config.PRINT_SCENE_INFORMATION = False
runpy.run_path("unitree_mujoco.py", run_name="__main__")
'
) > "$OUT/bridge.log" 2>&1 &
BRIDGE_PID=$!
sleep 5
if ! kill -0 "$BRIDGE_PID" 2>/dev/null; then
  echo 'BRIDGE_START_FAIL'
  exit 1
fi

printf '===== SDK2 LOWSTATE =====\n'
if ! timeout 23s env PYTHONPATH="${SDK}:${SIM}" "$PY" -u "$TESTS/verify_sdk.py" > "$OUT/sdk.log" 2>&1; then
  cat "$OUT/sdk.log"
  echo 'SDK2_LOWSTATE_FAIL'
  exit 1
fi
grep -E 'SDK2_LOWSTATE|SDK_SAMPLE' "$OUT/sdk.log" | tail -n 5

printf '===== ROS2 LOWSTATE + SPORTMODESTATE =====\n'
# Ensure the ROS interpreter uses only the apt ROS overlay, not the simulation venv.
unset PYTHONPATH
source "$ROOT/env/ros.sh"
source "$ROOT/env/dds.sh" r7
# Humble Cyclone RMW adds lo for ROS_LOCALHOST_ONLY; keep one interface declaration.
unset CYCLONEDDS_URI
if ! timeout 27s /usr/bin/python3 -u "$TESTS/verify_ros.py" > "$OUT/ros.log" 2>&1; then
  cat "$OUT/ros.log"
  echo 'ROS2_STATE_FAIL'
  exit 1
fi
grep -E 'ROS_LOWSTATE|ROS_SPORTSTATE|ROS2_STATES' "$OUT/ros.log" | tail -n 9

echo '===== D-TEAM GIT ====='
git -C "$REPO" status -sb | tee "$OUT/git_status.txt"
status="PASS"
