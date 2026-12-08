#!/usr/bin/env python3
"""Export the mutation campaign as two TSV tables next to the P1 tables (for the test records).

    python3 tools/p3_export_tsv.py --out results

writes
    results/p3-mutants-summary.tsv      one row per mutant: what it is, what the campaign concluded
    results/p3-by-instruction.tsv       one row per instruction: how many of the mutants in its scope its own
                                        tests detect, at which tier (T0 original cases, T1/T2 P1, T3 stress)
    results/p3-stress-by-instruction.tsv  the stress / boundary cases per instruction and their verdict on the
                                        unmutated build
from results/p3/mutants.json (runner/mutants.py --stage report).  The tables are deterministic, so
copies can be kept in my-records/ without going out of date with the report.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIERS = ("T0", "T1", "T2", "T3")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", default=str(ROOT / "results"))
    args = parser.parse_args()
    out = Path(args.out)
    report = json.loads((ROOT / "results" / "p3" / "mutants.json").read_text(encoding="utf-8"))["mutants"]
    report.sort(key=lambda r: r["id"])
    zh = json.loads((ROOT / "mutants" / "zh.json").read_text(encoding="utf-8"))     # Chinese wording of every mutant
    missing = [r["id"] for r in report if str(r["id"]) not in zh]
    if missing:
        print(f"warning: mutants/zh.json has no Chinese wording for {missing}")

    with (out / "p3-mutants-summary.tsv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(["id", "operator", "fault_class", "scope", "what", "what_zh", "status", "first_killed_at", "observed",
                    "killer", "killing_instruction", "detail", "killed_by_own_tests_at"])
        for r in report:
            k = r.get("killed_by") or {}
            own = ";".join(f"{i}:{t}" for i, t in sorted(r.get("killed_by_own", {}).items()))
            w.writerow([r["id"], r["operator"], r["fault_class"], " ".join(r["scope"]), r["what"], zh.get(str(r["id"]), r["what"]),
                        r["status"], k.get("tier", "-"), k.get("kind", "-"), k.get("id", "-"), k.get("instruction", "-"),
                        k.get("detail", "-"), own])

    insns = sorted({i for r in report for i in r["scope"]})
    with (out / "p3-by-instruction.tsv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(["instruction", "mutants_in_scope", *(f"own_kill_{t}" for t in TIERS),
                    "not_detected_by_own_tests", "score"])
        for i in insns:
            rows = [r for r in report if i in r["scope"]]
            own = {t: sum(1 for r in rows if r.get("killed_by_own", {}).get(i) == t) for t in TIERS}
            total = len(rows)
            w.writerow([i, total, *(own[t] for t in TIERS), total - sum(own.values()),
                        f"{sum(own.values()) / total if total else 0:.3f}"])
    mutants_killed = sum(1 for r in report if r["status"] == "killed")
    print(f"{len(report)} mutants: killed={mutants_killed}, "
          + ", ".join(f"{s}={sum(1 for r in report if r['status'] == s)}" for s in ("killed-out-of-scope-only", "survived")))

    # stress / boundary cases per instruction and their verdict on the unmutated build
    manifest = ROOT / "cases" / "p3-stress" / "manifest.jsonl"
    baseline = {}
    for line in (ROOT / "results" / "p3" / "baseline.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            if "p3-stress" in rec.get("case", ""):
                baseline[rec["id"]] = rec["verdict"]
    per: dict[str, dict] = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.strip():
            m = json.loads(line)
            row = per.setdefault(m["id"].split("/")[0], {"cases": 0, "A": 0, "T": 0, "U": 0, "PASS": 0, "policies": set()})
            row["cases"] += 1
            row[m["class"]] = row.get(m["class"], 0) + 1
            row["PASS"] += baseline.get(m["id"]) == "PASS"
            row["policies"].add(m.get("policy", ""))
    with (out / "p3-stress-by-instruction.tsv").open("w", encoding="utf-8", newline="") as stream:
        w = csv.writer(stream, delimiter="\t", lineterminator="\n")
        w.writerow(["instruction", "stress_cases", "spec_level_oracle", "expect_trap", "expect_un",
                    "pass_on_unmutated_build", "value_policies"])
        for i in sorted(per):
            row = per[i]
            w.writerow([i, row["cases"], row["A"], row["T"], row["U"], row["PASS"], len(row["policies"])])
    print("written", out / "p3-mutants-summary.tsv", ",", out / "p3-by-instruction.tsv", "and", out / "p3-stress-by-instruction.tsv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
