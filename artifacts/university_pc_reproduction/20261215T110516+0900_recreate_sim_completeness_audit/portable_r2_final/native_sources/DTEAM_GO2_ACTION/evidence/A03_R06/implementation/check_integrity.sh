#!/bin/bash
set -Eeuo pipefail
set -C
root=/home/spic/DTEAM_GO2_ACTION
std=/home/spic/DTEAM_GO2_STANDARD
e="$root/evidence/A03_R06"
phase=$1
[[ $phase == pre || $phase == after ]]
[[ $(realpath -e "$e") == "$e" ]]
export LC_ALL=C.UTF-8
exec > "$e/integrity.$phase.log" 2>&1
date -Is
for stage in A01 A02; do
  (cd "$root/evidence/$stage"; sha256sum --strict -c MANIFEST.sha256)
done
(cd "$root/evidence/A03"; sha256sum --strict -c MANIFEST.sha256)
(cd "$root/evidence/A03_R02"; sha256sum --strict -c MANIFEST.sha256)
(cd "$root/evidence/A03_R03"; sha256sum --strict -c MANIFEST.sha256)
(cd "$root/evidence/A03_R04"; sha256sum --strict -c MANIFEST.sha256)
(cd "$root/evidence/A03_R05"; sha256sum --strict -c MANIFEST.sha256)
sha256sum --strict -c "$root/evidence/A01/ORIGINALS.sha256"
printf '%s  %s\n' \
  6d4a13bd0234f327b882074bd335db44973d639154bbf3da5f21321ed172d1c1 "$std/tools/r1_drive.py" \
  cc8a30527e19d4d46d25a16413f060fbe0d4624c6e195186b470f354d660ccfe "$std/contracts/Go2_共通インターフェース.schema.json" | sha256sum --strict -c -
sim="$std/r9_mujoco_cpp"
ctl="$std/upstream/r9_mujoco_controller_candidate"
{
  cut -c67- "$root/evidence/A01/ORIGINALS.sha256"
  find "$root/evidence/A01" "$root/evidence/A02" "$root/evidence/A03" "$root/evidence/A03_R02" "$root/evidence/A03_R03" "$root/evidence/A03_R04" "$root/evidence/A03_R05" "$root/src" "$root/tests" \
    "$sim/unitree_robots/go2" "$ctl/R9_FREEZE/scripts" -type f -print
  printf '%s\n' "$root/docs/ACTION_ADAPTER_INTERFACE.md" \
    "$sim/simulate_r9/build/unitree_mujoco" "$sim/simulate_r9/config.yaml" \
    "$sim/mujoco-3.3.6/lib/libmujoco.so.3.3.6" "$sim/r9_c10_hardware_only.launch.py" \
    "$std/env/ros.sh" "$std/env/dds.sh" "$std/tools/sim_session.sh" "$std/tools/sim_acceptance.py" \
    "$std/tools/sim_result.py" "$std/tools/sim_capture.py" "$std/tools/sim_interface_probe.py"
  find "$ctl/install_r9" -name '*.so' -print
} | sort -u | while IFS= read -r file; do
  target=$(realpath -e -- "$file")
  [[ "$target" == /home/spic/DTEAM_GO2_* || "$target" == /mnt/c/Users/SPIC/* ]]
  sha256sum -- "$file"
  stat --printf '%i\t%s\t%y\t%z\t%n\n' -- "$file" >> "$e/metadata.$phase.tsv"
done > "$e/fingerprints.$phase.sha256"
