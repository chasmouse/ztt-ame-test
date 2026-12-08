#!/usr/bin/env bash
# Host-side launcher: run case JSONs inside the ztt-env container.
#
#   bash runner/run_host.sh --out results/p0 -j 8 <case.json>... [--batch list.txt] [--all-existing]
#
# Why a container: the host lacks libpython3.12, libtcmalloc_minimal, libhdf5
# and the bare-metal riscv toolchain that AME_gem5 and the harness need.  The
# long-lived container `ztt-env` (a snapshot of ame-env plus the missing
# runtime libs, see docs/05-reports/p0-environment.md) mounts the home directory and
# runs as the calling user, so every artifact stays owned by that user.
#
# Environment:
#   ZTT_CONTAINER  container name (default ztt-env)
#   ZTT_MUTANT     mutant id for the mutation campaign (forwarded; see mutants/README.md)
#   AME_GEM5, GEM5_BIN   another simulator tree / binary (forwarded when set)
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
container=${ZTT_CONTAINER:-ztt-env}

if ! docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null | grep -q true; then
    echo "container $container is not running (see docs/05-reports/p0-environment.md)" >&2
    exit 2
fi
pass=()                                   # docker exec does not inherit the host environment
[ -n "${ZTT_MUTANT:-}" ] && pass+=("-e" "ZTT_MUTANT=$ZTT_MUTANT")
[ -n "${AME_GEM5:-}" ] && pass+=("-e" "AME_GEM5=$AME_GEM5")
[ -n "${GEM5_BIN:-}" ] && pass+=("-e" "GEM5_BIN=$GEM5_BIN")
exec docker exec -u "$(id -u):$(id -g)" -e HOME=/tmp -w "$root" ${pass[@]+"${pass[@]}"} "$container" \
    python3 "$root/runner/run.py" "$@"
