#!/usr/bin/env bash
set -Eeuo pipefail
root=$1
source "$root/workspaces/DTEAM_GO2_STANDARD/env/ros.sh"
source "$root/workspaces/DTEAM_GO2_STANDARD/env/dds.sh" walk
unset FASTRTPS_DEFAULT_PROFILES_FILE
set +u
source "$root/workspaces/DTEAM_GO2_STANDARD/upstream/r9_mujoco_controller_candidate/install_r9/local_setup.bash"
set -u
export LD_LIBRARY_PATH="$root/workspaces/DTEAM_GO2_STANDARD/r9_sdk2/lib:$LD_LIBRARY_PATH"
exec python3 -B "$root/scripts/l12_candidate_contract.py"
