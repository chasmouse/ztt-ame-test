#!/usr/bin/env bash
# Show the read-back evidence of one run (newest artifacts of that case).
#
#   bash runner/evidence.sh <results-dir> <instruction>/<case-name>
#   bash runner/evidence.sh results/p1-try mconv.ew/fp32-to-fp16
#
# Prints the target address with its execution-trace line, and what the guest
# program observed: PASS/FAIL lines and the ACTUAL (read-back) values.
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
res=${1:?results dir, e.g. results/p1-try}
id=${2:?case id, e.g. mconv.ew/fp32-to-fp16}
d=$(ls -dt "$root/$res/$id"/case.* 2>/dev/null | head -1)
[[ -n $d ]] || { echo "no artifacts under $res/$id" >&2; exit 2; }
echo "== artifacts: ${d#$root/}"
sed -n '1,2p' "$d/target.log" | cut -c1-110
grep -E "^(PASS|FAIL|UNRESOLVED|N=|trap |ACTUAL)" "$d/run.log"
