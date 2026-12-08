#!/usr/bin/env bash
# Run the mutation campaign stage by stage against the mutated build (every stage is resumable).
#
#   bash runner/p3_all.sh                 # baseline, campaign, own, witness, report, tables
#   P3_JOBS=16 bash runner/p3_all.sh      # fewer parallel runs on a loaded machine
#
# Stages (see runner/mutants.py):
#   baseline  every case once with no mutant selected; only baseline-PASS cases may kill
#   campaign  T0 original cases -> T1/T2 P1 -> T3 stress (specification-level oracles)
#   sweep     every case of its scope against each mutant still alive (the tiers sample; this makes
#             "survived" exact)
#   own       complete "detected by the instruction's own cases" for shared mutants
#   witness   re-run the killing case of every detected mutant with the execution trace, keep artifacts
#   report    results/p3/mutants.json, summary.tsv, by-instruction.tsv
# Never run while the simulator binary is being rebuilt: processes started during the link get a
# half-written executable and show up as HARNESS_ERROR.
set -uo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$root"
export AME_GEM5=${AME_GEM5:-$(cd "$root/.." && pwd)/ztt-gem5-mut}
jobs=${P3_JOBS:-24}
for stage in baseline campaign sweep own witness report; do
  echo "== $(date +%T) stage $stage"
  bash runner/mut_host.sh --stage "$stage" -j "$jobs" 2>&1 | tee -a "results/p3-$stage.log" | tail -30
  rc=${PIPESTATUS[0]}
  if [ "$rc" -ne 0 ]; then
    echo "stage $stage failed (rc=$rc); fix and re-run: the stages resume where they stopped"
    exit "$rc"
  fi
done
python3 tools/p3_report.py
python3 tools/p3_export_tsv.py --out results
echo "== $(date +%T) done"
