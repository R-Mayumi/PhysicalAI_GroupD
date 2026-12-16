#!/bin/bash
set -Eeuo pipefail
set -C
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
source "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/scripts/native_env.sh"
e="/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/evidence/L22"
std="/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261212T175051+0900_sim_to_real_rev02/workspaces/DTEAM_GO2_STANDARD"
label=$1
kind=$2
[[ $label =~ ^(a03-r06-t0[1-3]|p02-[0-9][0-9])$ && ( $kind == debug || $kind == formal ) ]]
[[ $(realpath -e "$e/$kind") == "$e/$kind" ]]
if [[ $kind == formal ]]; then
  [[ $label =~ ^a03-r06-t0[1-3]$ ]]
  (cd "$e"; sha256sum --strict -c IMPLEMENTATION_FREEZE.sha256)
  if [[ $label != a03-r06-t01 ]]; then
    previous=$((10#${label##*t}-1))
    grep -qx PASS "$e/trial.a03-r06-t0$previous.status"
  fi
  mode=physical
else
  [[ $label =~ ^p02-[0-9][0-9]$ ]]
  grep -qx PASS "$e/P01.status"
  mode=prepare
fi
session="$label-$(cut -c1-8 /proc/sys/kernel/random/uuid)"
out="$e/$kind/$session"
mkdir "$out"
printf '%s\n' "$out" > "$e/trial.$label.path"
start=$(date +%s%N)
{
  date -Is
  printf 'outer_net=%s outer_pid=%s\n' "$(readlink /proc/self/ns/net)" "$(readlink /proc/self/ns/pid)"
  ps -eo pid,ppid,netns,pidns,args | awk '/unitree_mujoco|ros2_control_node|act01_adapter/ && !/ awk /'
} > "$out/host_before.log"
outer_net=$(readlink /proc/self/ns/net)
outer_pid=$(readlink /proc/self/ns/pid)
rc=0
timeout --foreground -k 45s 125s unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
  /bin/bash --noprofile --norc "/home/scg-hp2/pyhai_go2_workspace/artifacts/university_pc_reproduction/20261215T100742+0900_recreate_sim_l13_l23/workspaces/DTEAM_GO2_ACTION/evidence/A03_R06/implementation/supervisor.sh" "$std" "$out" "$session" "$outer_net" "$outer_pid" "$mode" \
  > "$out/session.log" 2>&1 || rc=$?
printf '%s\n' "$rc" > "$out/outer.exit"
{
  printf 'start_wall_ns=%s finish_wall_ns=%s\n' "$start" "$(date +%s%N)"
  ps -eo pid,ppid,netns,pidns,args | awk '/unitree_mujoco|ros2_control_node|act01_adapter/ && !/ awk /'
  if [[ -s $out/namespace.log ]]; then
    read -r inner_net inner_pid < <(sed -nE 's/^inner=net:\[([0-9]+)\]$/\1/p; s/^inner_pid=pid:\[([0-9]+)\]$/\1/p' "$out/namespace.log" | paste -sd' ' -)
    ps -eo pid=,ppid=,netns=,pidns=,args= | awk -v n="$inner_net" -v p="$inner_pid" '$3==n || $4==p' > "$out/host_trial_residual.log"
  fi
} > "$out/host_after.log"
printf '%s\n' "$out"
exit "$rc"
