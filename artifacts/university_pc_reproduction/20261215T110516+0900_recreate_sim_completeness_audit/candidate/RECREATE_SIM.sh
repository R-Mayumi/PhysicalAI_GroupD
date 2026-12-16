#!/usr/bin/env bash
set -Eeuo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd -P)
exec /usr/bin/python3 -B "$root/scripts/native_entry.py" "${@:-status}"
