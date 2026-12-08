#!/usr/bin/env python3
"""Classify P1 runs and build the data-type support matrix.

    python3 tools/p1_report.py cases/p1/manifest.jsonl results/p1/results.jsonl [-o report.md]

Classification of one case (case classes are defined in gen/p1_generate.py):

  class A (accepted-or-UN probe)         class U (UN required)
    PASS -> PASS (supported, correct)    PASS -> UN-OK (rejected, destination intact)
    UN + destination and flags intact    accepted -> ACCEPTED (bug unless soft)
         -> UN-CLEAN (unsupported)       UN but state changed -> UN-DIRTY
    UN + state changed -> UN-DIRTY
    no UN, result differs -> WRONG
  TRAP / UNRESOLVED / HARNESS_ERROR -> TRAP / INFRA
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

ORDER = ["PASS", "UN-CLEAN", "UN-OK", "UN-SETUP", "WRONG", "UN-DIRTY", "ACCEPTED", "TRAP", "INFRA"]
BAD = {"WRONG", "UN-DIRTY", "TRAP", "INFRA"}
TABLE_FAMILIES = ("mconv", "mfrint", "mpack", "munpack")
LIST_FAMILIES = ("bcast", "mmov.m.m", "mmov.a.m", "mmov.m.a")


def as_int(words):
    if isinstance(words, str):
        words = [words]
    return [int(w, 16) if isinstance(w, str) else int(w) for w in words]


def classify(m: dict, r: dict) -> tuple[str, str]:
    v, klass, actual = r["verdict"], m["class"], r.get("actual", {})
    mism = {x["name"] for x in r.get("mismatches", [])}
    if v == "PASS":
        return ("PASS" if klass == "A" else "UN-OK"), ""
    if v == "UNRESOLVED" and any(re.search(r"UNRESOLVED initial amestatus=0x0*1$", l) for l in r.get("guest", [])):
        return "UN-SETUP", "UN already set before the target: the datatype was rejected by msettyp/asettyp or a setup helper"
    if v in ("UNRESOLVED", "HARNESS_ERROR"):
        return "INFRA", "; ".join(r.get("log_tail", [])[-2:]) or v
    if v == "TRAP":
        t = r["traps"][0] if r.get("traps") else {}
        where = "at target" if r.get("target_hits") else "before target"
        return "TRAP", f"mcause={t.get('mcause')} mepc={t.get('mepc')} mtval={t.get('mtval')} ({where})"
    am = as_int(actual["amestatus"])[0] if "amestatus" in actual else None
    flags_ok = all(as_int(actual[k])[0] == 0 for k in ("amefflags", "amexsat") if k in actual)
    dst_ok = all(reg not in actual or as_int(actual[reg]) == as_int(m["old"][reg]) for reg in m["dst"])
    if am is not None and am & 1:
        detail = f"UN; destination intact={dst_ok}, flags untouched={flags_ok}"
        if klass == "A":
            return ("UN-CLEAN" if dst_ok and flags_ok else "UN-DIRTY"), detail
        return "UN-DIRTY", detail              # class U failed although UN was reported: state changed
    if klass == "U":
        return "ACCEPTED", "" if m.get("soft") else "spec requires UN here"
    what = "values" if mism - {"amestatus", "amefflags", "amexsat"} else "flags"
    return "WRONG", f"{what}: " + ", ".join(
        f"{x['name']}[{x['index']}]" if x["index"] is not None else x["name"] for x in r.get("mismatches", [])[:4])


def base_type(name: str) -> str:
    b = name.split("_")[0]                      # fp16_rtz -> fp16, i8sat_rod -> i8sat
    return b[:-3] if b.endswith("sat") else b


def type_order(t: str):
    fp = {"fp16": (0, 16, 0), "bf16": (0, 16, 1), "e4m3": (0, 8, 0), "e5m2": (0, 8, 1),
          "fp32": (0, 32, 0), "fp64": (0, 64, 0)}
    return fp[t] if t in fp else (1, int(t[1:]), 0 if t.startswith("i") else 1)


def table_key(fam: str, m: dict):
    """(op, source, destination) for the matrix families, else (group key)."""
    t = m["tuple"]
    if fam == "mfrint":
        op, (a, b) = m["id"].split("/")[0], t.split(" -> ")
    elif fam == "mconv":
        op, (a, b) = "", t.split(" -> ")
    elif fam == "mpack":
        op, (a, b) = "", t.split(" -> ")
        b = b.split(",")[0].strip()
    elif fam == "munpack":
        op, (a, b) = "", t.split(" -> ")
        a = a.split(",")[0].strip()
    else:
        return (m["id"].split("/")[0] if fam == "bcast" else "", t, m["class"])
    return (op, base_type(a), base_type(b))


def cell(statuses) -> str:
    c = collections.Counter(statuses)
    if len(c) == 1:
        return {"PASS": "ok", "UN-CLEAN": "UN", "UN-OK": "un!"}.get(next(iter(c)), next(iter(c)))
    return " ".join(f"{k}:{v}" for k, v in sorted(c.items()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("results", nargs="+")
    ap.add_argument("-o", "--out")
    args = ap.parse_args()
    manifest = {json.loads(l)["id"]: json.loads(l) for l in Path(args.manifest).read_text(encoding="utf-8").splitlines() if l.strip()}
    rows, seen = [], set()
    for path in args.results:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r["id"] not in manifest:
                continue
            rows = [x for x in rows if x[0]["id"] != r["id"]]      # a later run supersedes
            seen.add(r["id"])
            s, d = classify(manifest[r["id"]], r)
            rows.append((r, manifest[r["id"]], s, d))

    counts: dict = collections.defaultdict(collections.Counter)
    for r, m, s, d in rows:
        counts[m["family"]][s] += 1
    missing = [i for i in manifest if i not in seen]
    bad = [(s, r["id"], m["tuple"], d) for r, m, s, d in rows
           if s in BAD or (s == "ACCEPTED" and not m.get("soft"))]

    out = []
    w = out.append
    w("# P1 data-type coverage matrix\n")
    w("> Generated by `tools/p1_report.py` from `results/p1/results.jsonl`. SUT: AME_gem5 25.1.1.1-dev "
      "(built 2026-11-18).\n")
    w(f"{len(rows)} of {len(manifest)} manifest cases classified" + (f"; {len(missing)} not run" if missing else "") + ".\n")
    w("| status | meaning |\n|---|---|")
    w("| ok / PASS | tuple accepted, result and flags match the specification |")
    w("| UN / UN-CLEAN | amestatus.UN set, every destination register and the flags untouched: unsupported tuple (allowed, Ztt 2.4.4) |")
    w("| un! / UN-OK | a tuple the specification rules out was rejected with the destination intact |")
    w("| UN-SETUP | UN already set before the target: msettyp/asettyp rejected the datatype (Int4/Uint4 in an accumulator), so the tuple cannot be formed |")
    w("| WRONG | accepted, but the result or the flags differ from the specification (**bug**) |")
    w("| UN-DIRTY | UN was reported but a destination register or a flag changed (**bug**) |")
    w("| ACCEPTED | a tuple the specification rules out was accepted (**bug**, unless marked soft) |")
    w("| TRAP / INFRA | illegal instruction, or a harness / simulator failure |\n")
    w("## Summary\n")
    w("| family | " + " | ".join(ORDER) + " |")
    w("|---|" + "---|" * len(ORDER))
    tot = collections.Counter()
    for fam in sorted(counts):
        tot.update(counts[fam])
        w(f"| {fam} | " + " | ".join(str(counts[fam].get(k, "")) for k in ORDER) + " |")
    w("| **all** | " + " | ".join(f"**{tot.get(k, '')}**" for k in ORDER) + " |\n")

    groups: dict = collections.defaultdict(list)
    label: dict = {}
    for r, m, s, d in rows:
        k = table_key(m["family"], m)
        groups[(m["family"],) + k].append(s)
        label[(m["family"],) + k] = m

    for fam in LIST_FAMILIES:
        keys = sorted((k for k in groups if k[0] == fam), key=lambda k: (label[k]["class"], str(k)))
        if keys:
            w(f"## {fam}\n\n| tuple | class | variants | status |\n|---|---|---|---|")
            for k in keys:
                c = collections.Counter(groups[k])
                soft = " (soft)" if label[k].get("soft") else ""
                w(f"| {label[k]['tuple']} | {label[k]['class']}{soft} | {len(groups[k])} | "
                  + " ".join(f"{a}:{b}" for a, b in sorted(c.items())) + " |")
            w("")

    for fam in TABLE_FAMILIES:
        keys = [k for k in groups if k[0] == fam]
        if not keys:
            continue
        for op in sorted({k[1] for k in keys}):
            ks = [k for k in keys if k[1] == op]
            rws = sorted({k[2] for k in ks}, key=type_order)
            cls = sorted({k[3] for k in ks}, key=type_order)
            w(f"## {fam}{(' ' + op) if op else ''}\n")
            w("Rows: source datatype; columns: destination datatype. Each cell summarises every variant of the "
              "pair (6 rounding modes for floats; 4 rounding modes x saturating or not for integers). "
              "Classes A and U are counted together; `un!` marks a class-U pair.\n")
            w("| source \\ destination | " + " | ".join(cls) + " |")
            w("|---|" + "---|" * len(cls))
            for a in rws:
                cells = []
                for b in cls:
                    key = (fam, op, a, b)
                    cells.append(cell(groups[key]) if key in groups else "")
                w(f"| {a} | " + " | ".join(cells) + " |")
            w("")

    w("## Anomalies\n")
    w("| status | id | tuple | detail |\n|---|---|---|---|")
    for s, i, t, d in bad:
        w(f"| {s} | `{i}` | {t} | {d.replace('|', '/')} |")
    if not bad:
        w("| (none) | | | |")
    w("")
    if missing:
        w("## Not run\n\n" + ", ".join(f"`{i}`" for i in missing[:60]) + (" ..." if len(missing) > 60 else "") + "\n")

    text = "\n".join(out)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print("wrote", args.out)
    print(f"classified {len(rows)}/{len(manifest)}  " + " ".join(f"{k}={tot.get(k, 0)}" for k in ORDER if tot.get(k)))
    for s, i, t, d in bad[:80]:
        print(f"  {s:9} {i:46} {d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
