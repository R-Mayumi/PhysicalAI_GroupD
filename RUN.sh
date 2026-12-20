#!/bin/bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [[ -f ./local.env ]]; then
    set -a
    source ./local.env
    set +a
fi
case "$#:$*" in
  1:classroom) exec python3 -B classroom.py ;;
  1:reference) exec env G06_DFA_BACKEND=independent "${DFRT_FORMAL_PYTHON:-python3}" -B reproduce.py ;;
esac
for key in DFRT_STANDARD_ROOT DFRT_B03_ROOT DFRT_B02_SCHEMA DFRT_G03_ROOT DFRT_G04_ROOT DFRT_MCP_PYTHON DFRT_ASR_PYTHON DFRT_WHISPER_ROOT; do
  [[ -e "${!key:-}" ]] || { printf 'BLOCKED: set %s in local.env\n' "$key" >&2; exit 2; }
  [[ "${!key}" == /* ]] || { printf "BLOCKED: %s must be absolute\n" "$key" >&2; exit 2; }
  export "$key"
done
mkdir -p sim/runs
exec "$DFRT_MCP_PYTHON" -B sim/operate.py "$@"
