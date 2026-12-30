#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [[ ${1:-} == --setup ]]; then
  shift
  exec python3 configure.py "$@"
fi
exec python3 run.py "$@"
