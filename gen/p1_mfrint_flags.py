#!/usr/bin/env python3
"""mfrint flag matrix: one input value per case.

mfrint never produces an inexact result in the specification (6.34-6.37:
"a representable integral result is exact"; only a signalling NaN raises NV).
The broad P1 matrix showed extra NX bits for some inputs; this generator puts
a single value into every element so that a flag mismatch is attributed to
exactly one input class.

    python3 gen/p1_mfrint_flags.py        # writes cases/p1-flags/**.json + manifest.jsonl
"""
from __future__ import annotations

import json
import re
import sys

from common import REPO, desc, fp, raw, write_json, ztt as Z

OUT = REPO / "cases/p1-flags"
MANIFEST: list[dict] = []


def exact(x, dt):
    num, den = x.as_integer_ratio()
    r, flags = Z.round_to_fp(num < 0, abs(num), -(den.bit_length() - 1), dt)
    return None if flags else r


def probe_values(dt):
    """Named raw values of ``dt`` covering every input class of a round-to-integral op."""
    top, fm = (1 << dt.expw) - 1, (1 << dt.frac) - 1
    parts = lambda neg, exp, frac: Z.fp_from_parts(neg, exp, frac, dt)  # noqa: E731
    v = {"+0": 0, "-0": parts(True, 0, 0)}
    for name, x in (("1", 1), ("-1", -1), ("2", 2), ("1024.5", 1024.5), ("0.001953125", 0.001953125),
                    ("1.5", 1.5), ("-1.5", -1.5), ("0.5", 0.5), ("-0.5", -0.5), ("2.5", 2.5), ("-2.5", -2.5),
                    ("0.75", 0.75), ("-0.75", -0.75), ("3.5", 3.5), ("1+eps", 1.0 + 2.0 ** -dt.frac),
                    ("-(1+eps)", -(1.0 + 2.0 ** -dt.frac)), ("1-eps", 1.0 - 2.0 ** -dt.frac)):
        r = exact(float(x), dt)
        if r is not None:
            v[name] = r
    if dt.inf:
        v["+inf"], v["-inf"] = Z.infinity(dt), Z.infinity(dt, True)
    v["qNaN"] = Z.canonical_nan(dt)
    if dt.frac > 2:
        v["qNaN-payload"] = parts(False, top, (1 << (dt.frac - 1)) | 0x55)
    if dt.base != "e4m3":
        v["sNaN"] = parts(False, top, 1)
    v["max_finite"], v["-max_finite"] = Z.max_finite(dt), Z.max_finite(dt, True)
    v["min_normal"], v["-min_normal"] = parts(False, 1, 0), parts(True, 1, 0)
    v["min_normal*1.5"] = parts(False, 1, 1 << (dt.frac - 1))
    v["max_subnormal"], v["-max_subnormal"] = parts(False, 0, fm), parts(True, 0, fm)
    v["min_subnormal"], v["-min_subnormal"] = parts(False, 0, 1), parts(True, 0, 1)
    if fm >= 3:
        v["3*min_subnormal"], v["half_min_normal"] = parts(False, 0, 3), parts(False, 0, fm)
    for name, num in (("1/3", 1), ("-1/3", -1), ("1/5", 1), ("2/3", 2)):
        den = {"1/3": 3, "-1/3": 3, "1/5": 5, "2/3": 3}[name]
        v[name] = Z.round_to_fp(num < 0, abs(num) * 2 ** 60 // den, -60, dt)[0]
    return v


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.rglob("*.json"):
        if old.name != "manifest.jsonl":
            old.unlink()
    for op in "mnpz":
        instr = f"mfrint{op}.ew"
        for name in ("fp16", "bf16", "fp32", "fp64", "e4m3", "e5m2"):
            dt = fp(name)
            f, g = dt.pack_factor, dt.group
            nregs = Z.span_registers(dt, f)                      # registers holding f squares
            src = 1 if g == 1 else 2
            for vname, value in probe_values(dt).items():
                out, flags = Z.frint(value, dt, dt, op)
                hexes = lambda elems: [f"0x{w:08x}" for w in Z.elements_to_words(elems, dt, nregs)]  # noqa: E731
                src_words, dst_words, out_words = hexes([value] * (16 * f)), ["0xffffffff"] * (16 * nregs), hexes([out] * (16 * f))
                types = {f"m{src}": desc(dt), "m8": desc(dt)}
                tiles = {**{f"m{src + r}": src_words[16 * r:16 * r + 16] for r in range(nregs)},
                         **{f"m{8 + r}": dst_words[16 * r:16 * r + 16] for r in range(nregs)}}
                expect = {**{f"m{8 + r}": out_words[16 * r:16 * r + 16] for r in range(nregs)},
                          "amestatus": 0, "amefflags": flags, "amexsat": 0}
                case = {"instruction": instr, "fields": {"md": 8, "ms1": src},
                        "types": types, "tiles": tiles, "expect": expect}
                stem = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{name}-{vname}")   # same rule as runner/run.py
                path = write_json(OUT / instr / f"{stem}.json", case)
                dst = [f"m{8 + r}" for r in range(nregs)]
                MANIFEST.append({"id": f"{instr}/{stem}", "path": str(path.relative_to(REPO)), "class": "A",
                                 "soft": False, "family": "mfrint-flags", "tuple": f"{instr} {name} {vname}",
                                 "dst": dst, "old": {r: dst_words[16 * i:16 * i + 16] for i, r in enumerate(dst)},
                                 "note": f"input 0x{value:x}"})
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in MANIFEST), encoding="utf-8")
    print("mfrint flag probes:", len(MANIFEST))


if __name__ == "__main__":
    sys.exit(main())
