#!/usr/bin/env bash
# Run one case JSON inside the build container and print a structured verdict.
#   bash runner/one.sh <case.json> [results-dir]
# Thin wrapper over runner/run.py; from the host use runner/run_host.sh.
set -uo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[[ $# -ge 1 && -f "$1" ]] || { echo "usage: bash runner/one.sh <case.json> [results-dir]" >&2; exit 2; }
out=${2:-$(cd "$here/.." && pwd)/results/one}
exec python3 "$here/run.py" --out "$out" -j 1 "$@"
