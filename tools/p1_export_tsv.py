#!/usr/bin/env python3
"""Export P1 results as tab-separated tables, in the style of the test guide's
own record tables (my-records/r2-v019-summary.tsv).

    python3 tools/p1_export_tsv.py [--repo REPO] [--out DIR]

Writes
    p1-dtype-summary.tsv   one row per case of results/p1 (4985): status, target address, trace hits
    p1-flags-summary.tsv   one row per mfrint flag probe of results/p1-flags (904)
    p1-by-instruction.txt  per-instruction counts, for writing record sections
Status names are those of tools/p1_report.py.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
clean = lambda s: re.sub(r"[^A-Za-z0-9._-]+", "_", s)  # noqa: E731  (same rule as runner/run.py)


def load(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(HERE.parent))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    repo, out = Path(args.repo), Path(args.out)
    sys.path.insert(0, str(repo / "tools"))
    from p1_report import ORDER, classify
    out.mkdir(parents=True, exist_ok=True)

    man = {m["id"]: m for m in load(repo / "cases/p1/manifest.jsonl")}
    rows = load(repo / "results/p1/results.jsonl")
    per: dict = collections.defaultdict(collections.Counter)
    tuples: dict = collections.defaultdict(lambda: collections.defaultdict(set))
    with (out / "p1-dtype-summary.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("op\tcase\tclass\ttuple\tstatus\ttarget_address\ttarget_hits\tmnemonic\tdetail\n")
        for r in rows:
            m = man[r["id"]]
            status, detail = classify(m, r)
            op = r["id"].split("/")[0]
            pc = re.search(r"T0 : (0x[0-9a-f]+) @ztt_target", r.get("target_trace", ""))
            f.write("\t".join((op, r["id"].split("/", 1)[1], m["class"], m["tuple"], status,
                               pc.group(1) if pc else "", str(r["target_hits"]), r["mnemonic"],
                               detail.replace("\t", " "))) + "\n")
            per[op][status] += 1
            tuples[op][status].add(m["tuple"])

    fman = {}
    for m in load(repo / "cases/p1-flags/manifest.jsonl"):
        instr, stem = m["id"].split("/", 1)
        m["id"] = f"{instr}/{clean(stem)}"
        fman[m["id"]] = m
    per_f: dict = collections.defaultdict(collections.Counter)
    with (out / "p1-flags-summary.tsv").open("w", encoding="utf-8", newline="\n") as f:
        f.write("op\tdtype\tinput\tinput_hex\texpected_flags\tactual_flags\tresult\n")
        for r in load(repo / "results/p1-flags/results.jsonl"):
            m = fman[r["id"]]
            _, dtype, value = m["tuple"].split(" ", 2)
            mm = {x["name"]: (x["expected"], x["actual"]) for x in r.get("mismatches", [])}
            exp, act = mm.get("amefflags", (None, None))
            if exp is None:
                case = json.loads((repo / m["path"]).read_text(encoding="utf-8"))
                exp = act = case["expect"]["amefflags"]
                exp, act = hex(exp), hex(act)
            f.write("\t".join((r["id"].split("/")[0], dtype, value, m["note"].split(" ")[1], exp, act, r["verdict"])) + "\n")
            per_f[r["id"].split("/")[0]][r["verdict"]] += 1

    with (out / "p1-by-instruction.txt").open("w", encoding="utf-8", newline="\n") as f:
        for op in sorted(per):
            c = per[op]
            f.write(f"## {op}: total {sum(c.values())}  " + "  ".join(f"{k}={c.get(k, 0)}" for k in ORDER if c.get(k)) + "\n")
            for status in ORDER:
                if status in ("PASS",) or not tuples[op].get(status):
                    continue
                f.write(f"  {status} ({len(tuples[op][status])}): " + "; ".join(sorted(tuples[op][status])) + "\n")
        for op in sorted(per_f):
            f.write(f"## {op} flag probes: " + "  ".join(f"{k}={v}" for k, v in sorted(per_f[op].items())) + "\n")
    print(f"wrote 3 files to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
