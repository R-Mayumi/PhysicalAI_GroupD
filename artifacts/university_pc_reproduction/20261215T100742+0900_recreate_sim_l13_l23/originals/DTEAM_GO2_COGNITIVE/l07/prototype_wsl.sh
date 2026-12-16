#!/bin/bash
set -Eeuo pipefail
root="$(cd -- "$(dirname -- "$0")/.." && pwd -P)"
base="$root/evidence/L07/raw"
command=$1 id=$2
[[ $id =~ ^[A-Za-z0-9][A-Za-z0-9.-]{0,63}$ ]]
dir="$base/$id"
case "$command" in
  create)
    mkdir -- "$dir"
    mkdir -- "$dir/mailbox"
    ;;
  stop)
    [[ -d $dir/mailbox ]]
    touch "$dir/stop.request"
    shopt -s nullglob
    for trial in "$dir"/trial-* "$dir"/safety-*; do
      [[ -e $trial/outer.exit ]] || touch "$trial/stop.request"
    done
    ;;
  run)
    mode=$3 label=$4
    case "$mode:$label" in motion:trial-[1-3]|safety:safety-1) ;; *) exit 2 ;; esac
    export L06_BRIDGE="$dir/mailbox" L06_CODE="$root/l06" L06_STANDARD="$HOME/DTEAM_GO2_STANDARD"
    export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
    [[ -f $L06_BRIDGE/ready && ! -e $L06_BRIDGE/done && ! -e $dir/stop.request ]]
    out=$(mktemp -d "$dir/$label.XXXXXXXX")
    printf '%s\n' "$out"
    export L02_OBSERVATION="$out/state.json"
    # Supervisor opens the per-run stop marker while the outer timeout owns the namespace.
    trap 'touch "$out/stop.request"' INT TERM
    [[ ! -e $dir/stop.request ]] || touch "$out/stop.request"
    code=0
    timeout --foreground -k 15s 360s unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
      /bin/bash --noprofile --norc "$L06_CODE/stage/tools/sim_session.sh" "$L06_CODE/stage" "$out" "$mode" \
      "$(readlink /proc/self/ns/net)" > "$out/session.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "$out/outer.exit"
    exit "$code"
    ;;
  done)
    [[ -d $dir/mailbox ]]
    touch "$dir/mailbox/done"
    ;;
  *) exit 2 ;;
esac
