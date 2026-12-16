#!/bin/bash
set -Eeuo pipefail
set -C
w=/home/spic/DTEAM_GO2_ACTION
s=/home/spic/DTEAM_GO2_STANDARD
e="$w/evidence/A03_R06"
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
grep -qx PASS "$e/P01.status"
grep -qx PASS "$e/P02.status"
cd "$e"
sha256sum --strict -c IMPLEMENTATION_FREEZE.sha256 > "$e/formal/freeze_before.log"
for label in a03-r06-t01 a03-r06-t02 a03-r06-t03; do
  execution_rc=0
  bash "$e/implementation/run_trial.sh" "$label" formal || execution_rc=$?
  out=$(cat "$e/trial.$label.path")
  [[ $(realpath -e "$out") == "$out" && "$out" == "$e/formal/$label-"* ]]
  judge_rc=0
  PYTHONPATH="$w/src" "$s/envs/go2_contract/bin/python" "$e/implementation/verify_formal.py" "$out" || judge_rc=$?
  (cd "$e"; sha256sum --strict -c IMPLEMENTATION_FREEZE.sha256) > "$out/freeze_after.log"
  if [[ $execution_rc != 0 || $judge_rc != 0 ]]; then
    result=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"])' "$out/verification.json") || result=FAIL
    [[ $result != PASS ]] || result=FAIL
    printf '%s\n' "$result" > "$e/trial.$label.status"
    exit 1
  fi
  printf '%s\n' PASS > "$e/trial.$label.status"
done
