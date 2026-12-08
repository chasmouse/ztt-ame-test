#!/usr/bin/env bash
# Host-side launcher for the mutation campaign (P3, MutaKernel_v2 method).
#
#   bash runner/mut_host.sh --stage baseline
#   bash runner/mut_host.sh --stage campaign -j 16
#   bash runner/mut_host.sh --stage witness
#   bash runner/mut_host.sh --stage report
#
# Runs runner/mutants.py inside the long-lived container `ztt-env` (see
# runner/run_host.sh for why a container is needed) against the mutated build.
#
# Environment:
#   ZTT_CONTAINER  container name (default ztt-env)
#   AME_GEM5       the mutated source tree (default ../ztt-gem5-mut next to the repository,
#                  produced by mutants/apply_mutants.py from AME_gem5-ztt-v0.6-dev)
#   GEM5_BIN       simulator binary (default $AME_GEM5/build/RISCV/gem5.opt)
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
container=${ZTT_CONTAINER:-ztt-env}
export AME_GEM5=${AME_GEM5:-$(cd "$root/.." && pwd)/ztt-gem5-mut}
export GEM5_BIN=${GEM5_BIN:-$AME_GEM5/build/RISCV/gem5.opt}

if ! docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null | grep -q true; then
    echo "container $container is not running (see docs/05-reports/p0-environment.md)" >&2
    exit 2
fi
[[ -x "$GEM5_BIN" ]] || { echo "no simulator binary at $GEM5_BIN" >&2; exit 2; }
exec docker exec -u "$(id -u):$(id -g)" -e HOME=/tmp -w "$root" -e AME_GEM5 -e GEM5_BIN -e ZTT_TRACE=0 \
    "$container" python3 "$root/runner/mutants.py" "$@"
