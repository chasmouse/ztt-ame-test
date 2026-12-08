#!/usr/bin/env python3
"""Summarise the mfrint flag probes (cases/p1-flags): group the failures by
input value, which check failed, and expected versus actual flags."""
import collections
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "model"))
import ztt  # noqa: E402

clean = lambda s: re.sub(r"[^A-Za-z0-9._-]+", "_", s)  # noqa: E731  (same rule as runner/run.py)
man = {}
for line in (REPO / "cases/p1-flags/manifest.jsonl").read_text(encoding="utf-8").splitlines():
    m = json.loads(line)
    instr, stem = m["id"].split("/", 1)
    m["id"] = f"{instr}/{clean(stem)}"
    man[m["id"]] = m
rows = [json.loads(l) for l in (REPO / "results/p1-flags/results.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
bad = [r for r in rows if r["verdict"] != "PASS"]
print(f"flag probes: {len(rows)} run, {len(rows) - len(bad)} PASS, {len(bad)} not PASS")
groups = collections.defaultdict(list)
for r in bad:
    m = man[r["id"]]
    op, typ, val = m["tuple"].split(" ", 2)
    want = {x["name"]: x["expected"] for x in r["mismatches"]}
    got = {x["name"]: x["actual"] for x in r["mismatches"]}
    kind = ",".join(sorted(want)) or r["verdict"]
    exp = int(want.get("amefflags", "0x0"), 16)
    act = int(got.get("amefflags", "0x0"), 16)
    groups[(val, kind, ztt.flag_names(exp), ztt.flag_names(act))].append(f"{op[-1]}/{typ}")
for (val, kind, e, a), ids in sorted(groups.items(), key=lambda kv: (kv[0][1], kv[0][3], kv[0][2], kv[0][0])):
    ops = " ".join(sorted(ids))
    print(f"  input {val:15} failed {kind:10} flags expected [{e:5}] actual [{a:5}] x{len(ids):3}: {ops}")
