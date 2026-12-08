#!/usr/bin/env python3
"""Run (mutant, case) pairs against the mutated build.  Runs INSIDE the build
container; runner/mutants.py drives it through the host launcher.

    python3 runner/mut_batch.py --plan plan.jsonl --out results.jsonl -j 12

Plan line:  {"mutant": <int or null>, "case": "<case.json>", "tier": "T0", ...}
``mutant`` is passed to gem5 as ZTT_MUTANT (null / omitted: no mutant selected,
i.e. the unmodified behaviour of the mutated build).  Every other key is echoed
in the result record.  No artifacts are kept: the structured record is the
evidence (run with --keep, or use the witness stage of mutants.py, to keep them).

A case *fails* under a mutant when its verdict differs from PASS, i.e. when the
guest program observed a value / CSR / trap different from the expectation the
golden model produced.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run as base  # noqa: E402  (guide_lab, parse_log, AME_GEM5)

LOCK = threading.Lock()


def run_one(item: dict, out: Path, timeout: float = 180, keep: bool = False, trace: bool = False) -> dict:
    """Run one (mutant, case) pair and return its record."""
    case = Path(item["case"])
    mutant = item.get("mutant")
    work = Path(tempfile.mkdtemp(prefix=".m", dir=out))
    env = dict(os.environ, AME_GEM5=base.AME_GEM5, ZTT_RESULTS=str(work),
               ZTT_TIMEOUT=os.environ.get("ZTT_TIMEOUT", "60s"), ZTT_TRACE="1" if trace else "0")
    if mutant is None:
        env.pop("ZTT_MUTANT", None)
    else:
        env["ZTT_MUTANT"] = str(mutant)
    started = time.time()
    try:
        proc = subprocess.run(["bash", str(base.guide_lab() / "run.sh"), "case", str(case)],
                              capture_output=True, text=True, timeout=timeout, env=env, cwd=str(work))
        log, status = proc.stdout + proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as error:
        log, status = (error.stdout or "") + (error.stderr or "") + "\nharness timeout", 124
    artifacts = next((l.split(" ", 1)[1] for l in log.splitlines() if l.startswith("Artifacts: ")), None)
    result = base.parse_log(log, artifacts, status)
    if keep:
        (Path(artifacts or work) / "harness.log").write_text(log, encoding="utf-8")
    else:
        shutil.rmtree(work, ignore_errors=True)
    result.update({k: v for k, v in item.items() if k != "case"})
    result["case"] = str(case)
    result["elapsed_s"] = round(time.time() - started, 2)
    # keep the record small: the first mismatch / trap is the evidence
    result["mismatches"] = result["mismatches"][:3]
    result["traps"] = result["traps"][:1]
    result["guest"] = result["guest"][:8]
    result["log_tail"] = result.get("log_tail", [])[:4]
    result.pop("target_trace", None)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--plan", required=True, help="JSONL file of (mutant, case) items")
    parser.add_argument("--out", required=True, help="JSONL file for the result records (appended)")
    parser.add_argument("-j", "--jobs", type=int, default=12)
    parser.add_argument("--keep", action="store_true", help="keep harness artifacts under --scratch")
    parser.add_argument("--trace", action="store_true", help="enable the execution trace (slower)")
    parser.add_argument("--scratch", default=str(HERE.parent / "results" / "p3" / "scratch"))
    args = parser.parse_args()

    items = [json.loads(line) for line in Path(args.plan).read_text(encoding="utf-8").splitlines() if line.strip()]
    out = Path(args.scratch)
    out.mkdir(parents=True, exist_ok=True)
    try:
        os.nice(5)
    except OSError:
        pass
    started, counts, failures = time.time(), {}, 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool, \
            Path(args.out).open("a", encoding="utf-8") as stream:
        futures = [pool.submit(run_one, it, out, keep=args.keep, trace=args.trace) for it in items]
        for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
            r = future.result()
            counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
            failures += r["verdict"] != "PASS"
            with LOCK:
                stream.write(json.dumps(r, ensure_ascii=False) + "\n")
                stream.flush()
            if done % 200 == 0 or done == len(items):
                print(f"  {done}/{len(items)}  {time.time() - started:6.0f}s  "
                      f"non-PASS={failures}  {counts}", flush=True)
    print(f"done: {len(items)} runs in {time.time() - started:.0f}s, non-PASS={failures}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
