#!/usr/bin/env python3
"""Run case JSONs on AME_gem5 and collect structured verdicts.

Runs INSIDE the build container (it needs the bare-metal riscv toolchain and
the gem5 runtime libraries).  From the host use ``runner/run_host.sh``.

    python3 runner/run.py --out results/p0 -j 8 a.json b.json
    python3 runner/run.py --out results/p0 -j 8 --batch list.txt
    python3 runner/run.py --out results/p0 -j 8 --all-existing

Batch lines: ``<case.json>[ <expected-verdict>]``; ``#`` starts a comment.
``--all-existing`` runs every direct-instruction case stored directly under
``my-records/<instruction>/*.json`` in the test guide for the 20 R2 instructions
(folders of other rounds are skipped: see R2).

Layout produced under ``--out``:
    <case-id>/case.XXXXXX/   harness artifacts (probe.elf, m5out/, exec.log, target.log)
    results.jsonl            one JSON object per run (the machine-readable record)
    summary.tsv              id, verdict, expected, match, target_hits, mnemonic

Verdicts (what the guest reported):
    PASS        every check of the case matched (including "PASS expected trap")
    FAIL        a value / CSR mismatch, or an expected trap did not occur
    TRAP        an unexpected trap (mcause/mepc/mtval recorded)
    UNRESOLVED  the profile or the initial state was not what the case assumes
    HARNESS_ERROR  compile error, simulator crash or timeout
Exit status is 0 when every case with an expected verdict matched, else 1.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
AME_GEM5 = os.environ.get("AME_GEM5", str(ROOT.parent / "AME_gem5-ztt-v0.6-dev"))
VERDICTS = ("PASS", "FAIL", "TRAP", "UNRESOLVED", "HARNESS_ERROR")


def guide_lab() -> Path:
    lab = os.environ.get("ZTT_LAB")
    if lab:
        return Path(lab)
    guides = sorted(glob.glob(str(ROOT.parent / "AME_Dialect_*")))
    if not guides:
        sys.exit("ZTT_LAB not set and no AME_Dialect_* guide found next to the repository")
    return Path(guides[0]) / "isa"


def expand(path: str) -> Path:
    """Resolve a path as the result files record it: ``~/`` is the directory that holds the
    repository (the test guide and the simulator trees live there as its siblings)."""
    return ROOT.parent / path[2:] if path.startswith("~/") else Path(path)


def gem5_build_info() -> str:
    gem5 = Path(os.environ.get("GEM5_BIN", f"{AME_GEM5}/build/RISCV/gem5.opt"))
    try:
        out = subprocess.run([str(gem5), "--build-info"], capture_output=True,
                             text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    version = re.search(r"gem5 version (\S+)", out)
    compiled = re.search(r"compiled (.+)", out)
    return " ".join(x for x in (version.group(1) if version else "",
                                compiled.group(1) if compiled else "") if x) or "unknown"


R2 = ["mconv.ew", "mpack.ew.x", "munpack.ew.x", "mmov.m.m", "mmov.m.a", "mmov.a.m",
      "mcolbcast.ew.x", "mrowbcast.ew.x", "mfrintm.ew", "mfrintn.ew", "mfrintp.ew", "mfrintz.ew",
      "mmove8.m.x", "mmove16.m.x", "mmove32.m.x", "mmove64.m.x",
      "mmove8.x.m", "mmove16.x.m", "mmove32.x.m", "mmove64.x.m"]      # the 20 instructions of round R2


def existing_cases() -> list[Path]:
    """The tester's original direct cases: every case stored directly under
    my-records/<instruction>/ for the 20 R2 instructions (44 cases)."""
    records = guide_lab().parent / "my-records"
    cases = []
    for path in sorted(records.glob("*/*.json")):
        if path.parent.name not in R2:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and "instruction" in data:
            cases.append(path)
    return cases


def case_id(path: Path) -> str:
    try:
        instruction = json.loads(path.read_text(encoding="utf-8")).get("instruction", "")
    except (OSError, ValueError, AttributeError):
        instruction = ""
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", path.stem)
    return f"{instruction}/{name}" if instruction else name


def parse_case(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return {"error": str(error)}
    expect = data.get("expect", {}) if isinstance(data, dict) else {}
    return {"instruction": data.get("instruction") if isinstance(data, dict) else "",
            "expect_un": bool(expect.get("amestatus", 0) & 1) if isinstance(expect, dict) else False,
            "expect_trap": data.get("expect_trap") if isinstance(data, dict) else None}


ACTUAL = re.compile(r"^ACTUAL (\S+)((?: 0x[0-9a-f]+)*)$")
MISMATCH = re.compile(r"^FAIL (\S+?)(?:\[(\d+)\])? expected=(0x[0-9a-f]+) actual=(0x[0-9a-f]+)")
TRAP = re.compile(r"^trap mcause=(\d+) mepc=(0x[0-9a-f]+) mtval=(0x[0-9a-f]+)")


def parse_log(log: str, artifacts: str | None, status: int) -> dict:
    result = {"verdict": "HARNESS_ERROR", "status": status, "traps": [],
              "mismatches": [], "actual": {}, "target_hits": 0, "mnemonic": "",
              "guest": []}
    lines = log.splitlines()
    for line in lines:
        if line.startswith(("PASS", "FAIL", "UNRESOLVED", "N=", "trap ", "error:", "riscv64-unknown-elf-gcc:")):
            result["guest"].append(line)
        m = ACTUAL.match(line)
        if m:
            values = m.group(2).split()
            result["actual"][m.group(1)] = values[0] if len(values) == 1 else values
        m = MISMATCH.match(line)
        if m:
            result["mismatches"].append({"name": m.group(1), "index": int(m.group(2)) if m.group(2) else None,
                                         "expected": m.group(3), "actual": m.group(4)})
        m = TRAP.match(line)
        if m:
            result["traps"].append({"mcause": int(m.group(1)), "mepc": m.group(2), "mtval": m.group(3)})
    if status == 0 and any(l.startswith("PASS") for l in lines):
        result["verdict"] = "PASS"
    elif any(t["mcause"] is not None for t in result["traps"]) and "FAIL unexpected trap" in lines:
        result["verdict"] = "TRAP"
    elif "FAIL expected trap did not occur" in lines:
        result["verdict"] = "FAIL"
    elif result["mismatches"]:
        result["verdict"] = "FAIL"
    elif any(l.startswith("UNRESOLVED") for l in lines):
        result["verdict"] = "UNRESOLVED"
    elif status != 0:
        # the guest exited non-zero without a recognised verdict line
        result["verdict"] = "HARNESS_ERROR"
    if artifacts:
        trace = Path(artifacts) / "m5out" / "exec.log"
        if trace.is_file():
            hits = []
            with trace.open(encoding="utf-8", errors="replace") as stream:
                for line in stream:
                    if "@ztt_target" in line:
                        hits.append(line.rstrip())
            result["target_hits"] = len(hits)
            if hits:
                m = re.search(r"@ztt_target\s*:\s*(\S+)", hits[0])
                result["mnemonic"] = m.group(1) if m else ""
                result["target_trace"] = hits[0][:2000]
    if result["verdict"] == "HARNESS_ERROR":
        result["log_tail"] = lines[-15:]
    return result


def run_case(case: Path, out: Path, expected: str, suite: str, build: str, light: bool = False) -> dict:
    case_id_ = case_id(case)
    if light:                                     # private scratch dir: never touch existing artifacts
        work = Path(tempfile.mkdtemp(prefix=".", dir=out))
    else:
        work = out / case_id_
        if work.exists():                         # keep artifacts of repeated runs separate
            n = 1
            while (out / f"{case_id_}.{n}").exists():
                n += 1
            work = out / f"{case_id_}.{n}"
    work.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, AME_GEM5=AME_GEM5, ZTT_RESULTS=str(work),
               ZTT_TIMEOUT=os.environ.get("ZTT_TIMEOUT", "60s"))
    started = time.time()
    try:
        proc = subprocess.run(["bash", str(guide_lab() / "run.sh"), "case", str(case)],
                              capture_output=True, text=True, timeout=180, env=env,
                              cwd=str(work))
        log, status = proc.stdout + proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as error:
        log, status = (error.stdout or "") + (error.stderr or "") + "\nharness timeout", 124
    elapsed = time.time() - started
    artifacts = next((l.split(" ", 1)[1] for l in log.splitlines() if l.startswith("Artifacts: ")), None)
    result = parse_log(log, artifacts, status)
    if light:                                     # the structured record is the evidence
        shutil.rmtree(work, ignore_errors=True)
        result["target_trace"] = result.get("target_trace", "")[:300]
        if result["verdict"] == "PASS":           # read-back equals the expectation
            result.pop("actual", None)
            result.pop("guest", None)
    else:
        (work / "harness.log").write_text(log, encoding="utf-8")
    meta = parse_case(case)
    result.update({
        "id": case_id_, "suite": suite, "case": str(case),
        "sha256": hashlib.sha256(case.read_bytes()).hexdigest()[:16],
        "instruction": meta.get("instruction", ""), "expect_un": meta.get("expect_un", False),
        "expect_trap": meta.get("expect_trap"), "expect_verdict": expected,
        "match": (result["verdict"] == expected) if expected else None,
        "artifacts": artifacts, "elapsed_s": round(elapsed, 2), "gem5": build,
    })
    return result


def write_summary(out: Path, results: list[dict]) -> None:
    with (out / "results.jsonl").open("a", encoding="utf-8") as stream:
        for r in results:
            stream.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (out / "summary.tsv").open("a", encoding="utf-8") as stream:
        for r in results:
            stream.write("\t".join(str(x) for x in (
                r["id"], r["verdict"], r["expect_verdict"] or "-",
                {True: "yes", False: "NO", None: "-"}[r["match"]],
                r["expect_un"], r["target_hits"], r["mnemonic"], r["elapsed_s"])) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("cases", nargs="*", help="case JSON files")
    parser.add_argument("--batch", action="append", default=[], help="file with case paths")
    parser.add_argument("--manifest", help="manifest.jsonl written by gen/p1_generate.py")
    parser.add_argument("--family", default="", help="comma list of families to take from --manifest")
    parser.add_argument("--all-existing", action="store_true")
    parser.add_argument("--out", required=True)
    parser.add_argument("-j", "--jobs", type=int, default=8)
    parser.add_argument("--suite", default="")
    parser.add_argument("--light", action="store_true",
                        help="keep only the structured record (results.jsonl), not the per-case artifacts")
    args = parser.parse_args()

    def resolve(p: str) -> Path:
        path = Path(p).expanduser()
        if not path.is_file():
            parser.error(f"case file not found: {p}")
        return path.resolve()

    todo: list[tuple[Path, str]] = [(resolve(c), "") for c in args.cases]
    for batch in args.batch:
        for line in Path(batch).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].split()
            if line:
                todo.append((resolve(line[0]), line[1] if len(line) > 1 else ""))
    if args.manifest:
        repo = Path(__file__).resolve().parent.parent
        families = {f for f in args.family.split(",") if f}
        for line in Path(args.manifest).read_text(encoding="utf-8").splitlines():
            if line.strip():
                entry = json.loads(line)
                if not families or entry["family"] in families:
                    todo.append((resolve(str(repo / entry["path"])), ""))
    if args.all_existing:
        seen = [p for p, _ in todo]
        todo += [(c.resolve(), "") for c in existing_cases() if c.resolve() not in seen]
    if not todo:
        parser.error("no cases given")

    out = Path(args.out).resolve()             # absolute: the harness resolves ZTT_RESULTS against its cwd
    out.mkdir(parents=True, exist_ok=True)
    build = gem5_build_info()
    suite = args.suite or out.name
    try:
        os.nice(5)                       # shared server: yield to other users
    except OSError:
        pass
    verbose = len(todo) <= 60

    results: list[dict] = []
    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(args.jobs, 16))) as pool:
        futures = [pool.submit(run_case, case, out, expected, suite, build, args.light)
                   for case, expected in todo]
        for done, future in enumerate(concurrent.futures.as_completed(futures), 1):
            r = future.result()
            results.append(r)
            if verbose:
                print(f"{r['verdict']:13} {r['id']:46} hits={r['target_hits']:<4} "
                      f"{r['mnemonic']:22} {r['elapsed_s']:5.1f}s", flush=True)
            elif done % 250 == 0 or done == len(todo):
                print(f"  {done}/{len(todo)}  {time.time() - started:6.0f}s  "
                      f"non-PASS={sum(x['verdict'] != 'PASS' for x in results)}", flush=True)
    order = {c: i for i, (c, _) in enumerate(todo)}
    results.sort(key=lambda r: order[Path(r["case"])])
    write_summary(out, results)

    counts = {v: sum(r["verdict"] == v for r in results) for v in VERDICTS}
    print("\nsummary:", " ".join(f"{k}={v}" for k, v in counts.items() if v), f"total={len(results)}",
          f"wall={time.time() - started:.0f}s")
    print(f"results: {out / 'results.jsonl'}")
    others = [r for r in results if r["verdict"] not in ("PASS", "FAIL")]
    for r in (results if verbose else others)[:40]:
        if r["verdict"] != "PASS":
            detail = r["mismatches"][:2] or r["traps"][:1] or r.get("log_tail", [])[:2]
            print(f"  {r['verdict']:13} {r['id']}  {detail}")
    if not verbose:
        print(f"  (PASS={counts['PASS']} FAIL={counts['FAIL']}; classify FAILs with tools/p1_report.py)")
    mismatches = [r["id"] for r in results if r["match"] is False]
    if mismatches:
        print("verdict differs from expectation:", ", ".join(mismatches))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
