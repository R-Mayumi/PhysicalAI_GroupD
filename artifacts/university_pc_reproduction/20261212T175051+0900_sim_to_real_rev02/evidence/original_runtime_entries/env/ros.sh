#!/usr/bin/env bash
# Load the APT Humble underlay and the standard Unitree message overlay.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  printf 'Source this file from a fresh Bash shell.\n' >&2
  exit 2
fi

_go2_setup_ros() {
  local root status=0 nounset=0
  if [[ -n ${DTEAM_GO2_ENV_KIND:-}${ROS_DISTRO:-}${VIRTUAL_ENV:-}${CONDA_PREFIX:-}${AMENT_PREFIX_PATH:-}${COLCON_PREFIX_PATH:-}${PYTHONPATH:-} ||
        "$PATH:${LD_LIBRARY_PATH:-}:${CMAKE_PREFIX_PATH:-}:" == *"/DTEAM_GO2/"* ]]; then
    printf 'Start a fresh Bash shell before sourcing the ROS entry.\n' >&2
    return 1
  fi
  root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P) || return
  local overlay="$root/upstream/unitree_ros2/cyclonedds_ws/install/local_setup.bash"
  [[ -r /opt/ros/humble/setup.bash && -r $overlay ]] || {
    printf 'APT Humble or the standard Unitree overlay is missing.\n' >&2
    return 1
  }
  if [[ $- == *u* ]]; then nounset=1; set +u; fi
  if source /opt/ros/humble/setup.bash && source "$overlay"; then
    status=0
  else
    status=$?
  fi
  if (( nounset )); then set -u; fi
  (( status == 0 )) || return "$status"
  export DTEAM_GO2_WORKSPACE="$root" DTEAM_GO2_ENV_KIND=ros
}
if _go2_setup_ros; then
  unset -f _go2_setup_ros
else
  unset -f _go2_setup_ros
  return 1
fi
