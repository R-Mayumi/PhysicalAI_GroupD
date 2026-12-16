#!/bin/bash
set -euo pipefail
[[ $# == 2 && $2 == 0 && -s $1 ]] || exit 1
# The Humble formatter emits name, type, and state separated by whitespace.
sed -E $'s/\x1b\\[[0-9;]*m//g' -- "$1" | LC_ALL=C awk '
  BEGIN {
    expected["joint_state_broadcaster"] = 1
    expected["unitree_guide_controller"] = 1
  }
  NF {
    if (NF != 3 || $1 !~ /^[a-zA-Z0-9_\/]+$/ || $2 !~ /^[a-zA-Z0-9_.-]+\/[a-zA-Z0-9_.-]+$/) invalid=1
    if (++seen[$1] != 1) invalid=1
    if (($1 in expected) && $3 != "active") invalid=1
  }
  END {
    for (name in expected) if (seen[name] != 1) invalid=1
    exit (invalid ? 1 : 0)
  }'
