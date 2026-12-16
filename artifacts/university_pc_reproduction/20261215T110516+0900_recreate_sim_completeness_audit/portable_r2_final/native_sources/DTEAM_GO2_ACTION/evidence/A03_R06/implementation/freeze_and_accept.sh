#!/bin/bash
set -Eeuo pipefail
set -C
e=/home/spic/DTEAM_GO2_ACTION/evidence/A03_R06
w=/home/spic/DTEAM_GO2_ACTION
s=/home/spic/DTEAM_GO2_STANDARD
cd "$e"
grep -qx PASS P01.status
grep -qx PASS P02.status
[[ $(systemctl show systemd-timesyncd.service -p ActiveState --value) == inactive ]]
[[ $(cat /sys/module/hv_utils/parameters/timesync_implicit) == Y ]]
r=$(cat "$e/trial.p02-01.path")
python3 "$e/implementation/wire_check.py" "$r" "$w/evidence/A03_R05/implementation/analyze.py" > "$r/wire_observation.json"
find implementation -maxdepth 1 -type f -print0 | sort -z | xargs -0 sha256sum > IMPLEMENTATION_FREEZE.sha256
sha256sum -- "$s/tools/r1_drive.py" "$s/contracts/Go2_共通インターフェース.schema.json" \
 "$w/src/ros_node.py" "$w/src/adapter.py" "$w/src/executors.py" "$s/env/ros.sh" "$s/env/dds.sh" \
 "$s/r9_mujoco_cpp/simulate_r9/build/unitree_mujoco" "$s/r9_mujoco_cpp/unitree_robots/go2/scene.xml" \
 "$s/r9_mujoco_cpp/unitree_robots/go2/go2.xml" "$s/r9_mujoco_cpp/simulate_r9/config.yaml" \
 "$s/upstream/r9_mujoco_controller_candidate/R9_FREEZE/scripts/r9_d11_trace.py" \
 "$s/upstream/r9_mujoco_controller_candidate/install_r9/unitree_guide_controller/lib/unitree_guide_controller/libunitree_guide_controller.so" \
 "$e/FORMAL_PLAN.md" "$e/P01.status" "$e/P02.status" "$r/p02_verification.json" \
 "$r/r06_time_summary.json" "$e/raw/service_before_formal.log" >> IMPLEMENTATION_FREEZE.sha256
bash "$e/implementation/run_acceptance.sh"
