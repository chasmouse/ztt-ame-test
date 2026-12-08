#!/usr/bin/env python3
"""Minimal reproductions for the bugs found in P1: one input value per case.

    python3 gen/bug_repro.py        # writes cases/bugs/*.json

BUG-001  mfrint{m,n,p,z}.ew raise amefflags.NX for every non-integral input
         (spec 6.34-6.37: a representable integral result is exact).
BUG-002  mconv.ew Int128/Uint128 -> FP32/FP64 ignores the destination rounding
         mode and raises no NX (spec 6.2.3: rounding is selected by the
         destination datatype; NX whenever the delivered result differs).
"""
from __future__ import annotations

import json
import sys

from common import REPO, desc, fp, integer, raw, write_json, ztt as Z

OUT = REPO / "cases/bugs"
hexes = lambda words: [f"0x{w:08x}" for w in words]  # noqa: E731
cases = []


def emit(stem, instr, fields, types, tiles, expect, bug, title):
    path = write_json(OUT / f"{stem}.json", {"instruction": instr, "fields": fields, "types": types,
                                             "tiles": tiles, "expect": expect})
    cases.append({"id": f"{instr}/{stem}", "path": str(path.relative_to(REPO)), "bug": bug, "title": title})


def main():
    # ---- BUG-001: every element 1.5, no flag expected (all four directions) ----
    F16 = fp("fp16")
    for op, word in (("m", "floor"), ("n", "nearest"), ("p", "ceil"), ("z", "trunc")):
        out, flags = Z.frint(raw(1.5, F16), F16, F16, op)
        emit(f"BUG-001-mfrint{op}-fp16-1.5", f"mfrint{op}.ew", {"md": 8, "ms1": 1},
             {"m1": desc(F16), "m8": desc(F16)},
             {"m1": hexes(Z.elements_to_words([raw(1.5, F16)] * 32, F16, 1)), "m8": ["0xffffffff"] * 16},
             {"m8": hexes(Z.elements_to_words([out] * 32, F16, 1)), "amestatus": 0, "amefflags": flags, "amexsat": 0},
             "BUG-001", f"mfrint{op}.ew FP16 -> FP16, all elements 1.5 ({word})")

    # ---- BUG-002: Int128 2^127-1 -> FP32 ----
    I128 = integer(128)
    src_words = Z.elements_to_words([2 ** 127 - 1] * 16, I128, 4)      # one square = m4..m7
    tiles = {f"m{4 + r}": hexes(src_words[16 * r:16 * r + 16]) for r in range(4)}
    tiles["m9"] = ["0xffffffff"] * 16
    for mode, tag in ((1, "rtz"), (0, "rne")):
        dst = fp("fp32", mode)
        value, fl = Z.convert(2 ** 127 - 1, I128, dst)
        emit(f"BUG-002-mconv-i128-fp32-{tag}", "mconv.ew", {"md": 9, "ms1": 4},
             {"m4": desc(I128), "m9": desc(dst)}, dict(tiles),
             {"m9": hexes(Z.elements_to_words([value] * 16, dst, 1)), "amestatus": 0,
              "amefflags": fl, "amexsat": 0},
             "BUG-002", f"mconv.ew Int128 2^127-1 -> FP32 ({tag.upper()})")
    # ---- BUG-002b: double rounding bites even in the default RNE mode ----
    # 2^100 + 2^76 + 2^35 lies just above the FP32 midpoint (2^100 + 2^76), so the
    # correct RNE result is the next FP32 number up.  Rounding first to a 64-bit
    # significand (long double) lands exactly on the midpoint, which then ties to even.
    tricky = 2 ** 100 + 2 ** 76 + 2 ** 35
    value, fl = Z.convert(tricky, I128, fp("fp32"))
    src_words = Z.elements_to_words([tricky] * 16, I128, 4)
    tiles = {f"m{4 + r}": hexes(src_words[16 * r:16 * r + 16]) for r in range(4)}
    tiles["m9"] = ["0xffffffff"] * 16
    emit("BUG-002-mconv-i128-fp32-double-rounding", "mconv.ew", {"md": 9, "ms1": 4},
         {"m4": desc(I128), "m9": desc(fp("fp32"))}, dict(tiles),
         {"m9": hexes(Z.elements_to_words([value] * 16, fp("fp32"), 1)), "amestatus": 0,
          "amefflags": fl, "amexsat": 0},
         "BUG-002", "mconv.ew Int128 2^100+2^76+2^35 -> FP32 (RNE): double rounding")
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases), encoding="utf-8")
    for c in cases:
        print(c["id"], "-", c["title"])


if __name__ == "__main__":
    sys.exit(main())
