#!/bin/bash
set -Eeuo pipefail
w=$(cd -- "$(dirname -- "$0")" && pwd -P)
s="$HOME/DTEAM_GO2_STANDARD"
c="$HOME/DTEAM_GO2_COGNITIVE"
raw="$w/evidence/P01/raw"
name="$2"
[[ $name =~ ^[a-z0-9][a-z0-9-]{0,42}$ ]]
out="$raw/runs/$name"
case "$1" in
  prepare)
    mkdir -p "$raw/runs"
    mkdir "$out"
    mkdir "$out/bridge"
    ;;
  stop)
    [[ -d $out ]]
    touch "$out/stop.request"
    ;;
  run)
    [[ -f $out/bridge/ready && ! -e $out/bridge/done && ! -e $out/stop.request ]]
    printf 'P01 session %s\n' "$out"
    trap 'touch "$out/stop.request"' INT TERM
    rc=0
    timeout --foreground -k 10s 430s unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc \
      /bin/bash --noprofile --norc "$w/src/isolated.sh" "$w" "$s" "$c" "$out" "$(readlink /proc/self/ns/net)" \
      > "$out/session.log" 2>&1 || rc=$?
    touch "$out/bridge/done"
    printf '%s\n' "$rc" > "$out/outer.exit"
    exit "$rc"
    ;;
  verify)
    mkdir -p "$out/verified"
    python3 "$w/src/evaluate.py" "$out" "$out/verified" "$s"
    ;;
  *) echo 'SCAN_01.sh prepare|run|stop|verify SESSION' >&2; exit 2 ;;
esac
