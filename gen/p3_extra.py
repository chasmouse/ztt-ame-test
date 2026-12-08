#!/usr/bin/env python3
"""Extra cases prompted by the survivors of the first mutation campaign (cases/p3-extra/).

  1. Datatype descriptor sweep (2.4.1 - 2.4.3, 6.1.3).  Every standard encoding must be accepted; a
     reserved bit, an undefined rounding code, an Inf/Denorm variant that is not in Table 5, an
     exponent or size field that names no listed type, the custom bit, zero or a value above 32 bits
     make the datatype unknown, hence the tuple unsupported: amestatus.UN and no destination write.
     Each descriptor is probed with ``mmov.m.m`` (same datatype on both operands), so the case
     belongs to an instruction and checks both outcomes: accepted -> bit copy, unknown -> UN and the
     destination untouched.
  2. Int128/Uint128 -> FP16/FP32/FP64 at the rounding ties, all rounding modes.  The values have at
     most 64 significant bits, so they take the simulator's long-double conversion path without
     triggering BUG-002 (which needs more than 64 significant bits).  They reach code that the P1
     matrix could only reach through cases that fail because of BUG-002.
  3. FP64 -> FP16 within half an FP32 ulp of a tie, all rounding modes (double rounding).

    python3 gen/p3_extra.py             # (re)writes cases/p3-extra/**.json + manifest.jsonl
"""
from __future__ import annotations

import json
import sys

from common import REPO, fp, integer, raw, write_json, ztt as Z  # noqa: F401
import p1_generate as p1
import p3_stress as P

OUT = REPO / "cases" / "p3-extra"
p1.OUT = OUT
p1.MANIFEST = []


# --------------------------------------------------------------------------
# 1. datatype descriptor sweep
# --------------------------------------------------------------------------
def fp_desc(bits, expw, inf, den, rnd=0):
    return (expw << 26) | (rnd << 22) | (inf << 21) | (den << 20) | (1 << 8) | bits


def int_desc(bits, sign, sat, rnd=0):
    return (sign << 30) | (sat << 29) | (rnd << 27) | bits


SIZES = [1, 2, 3, 4, 5, 6, 7, 9, 10, 12, 15, 17, 20, 24, 31, 33, 40, 48, 63, 65, 80, 96, 127, 128, 129, 192, 255]


def descriptors() -> dict:
    out: dict[int, str] = {}

    def add(desc, stem):
        out.setdefault(desc & ((1 << 64) - 1), stem)
    for base, (bits, expw, inf) in Z.FP_FORMATS.items():
        for rnd in range(16):
            add(fp_desc(bits, expw, inf, 1, rnd), f"std-{base}-rnd{rnd}" if rnd <= 5 else f"rnd-code-{rnd}-{base}")
        for inf_b, den_b in ((0, 1), (1, 0), (0, 0)):
            if (inf_b, den_b) != (inf, 1):
                add(fp_desc(bits, expw, inf_b, den_b), f"inf{inf_b}-den{den_b}-{base}")
    for bits in Z.INT_SIZES:
        for sign in (0, 1):
            for sat in (0, 1):
                for rnd in range(4):
                    add(int_desc(bits, sign, sat, rnd), f"std-{'i' if sign else 'u'}{bits}{'sat' if sat else ''}-rnd{rnd}")
    for b in range(9, 20):                                     # reserved 19:9 of the float class
        add(fp_desc(32, 8, 1, 1) | (1 << b), f"fp32-reserved-b{b}")
        add(fp_desc(16, 5, 1, 1) | (1 << b), f"fp16-reserved-b{b}")
    for b in range(9, 27):                                     # reserved 26:9 of the integer class
        add(int_desc(32, 1, 0) | (1 << b), f"i32-reserved-b{b}")
    for bits in (8, 16, 32, 64):                               # exponent-width field sweep
        for expw in range(1, 32):
            add(fp_desc(bits, expw, 1, 1), f"exp{expw}-size{bits}")
    for expw in range(1, 32):
        add(fp_desc(8, expw, 0, 1), f"exp{expw}-size8-noinf")
    for expw in (5, 8, 11):                                    # size-field sweep
        for bits in SIZES:
            add(fp_desc(bits, expw, 1, 1), f"size{bits}-exp{expw}")
    for bits in SIZES:
        for sign in (0, 1):
            add(int_desc(bits, sign, 0), f"int-size{bits}-sign{sign}")
    for base, (bits, expw, inf) in Z.FP_FORMATS.items():
        add(fp_desc(bits, expw, inf, 1) | (1 << 31), f"custom-{base}")
    for bits in Z.INT_SIZES:
        add(int_desc(bits, 1, 0) | (1 << 31), f"custom-i{bits}")
    add(0, "zero")
    return out                                    # values above 32 bits cannot be expressed through the harness


def emit_probing_unsupported(c, unsupported: bool):
    """mmov.m.m probe of one descriptor.  msettyp already reports UN for an unknown datatype, so the
    harness must expect amestatus.UN *before* the target instruction (initial_status)."""
    data = {"instruction": c.instr, "fields": c.fields}
    for key in ("types", "tiles", "registers", "before", "after"):
        value = getattr(c, key)
        if value:
            data[key] = value
    if unsupported:
        data["initial_status"] = 1
    data["expect"] = c.expect
    path = write_json(OUT / c.instr / f"{c.stem}.json", data)
    p1.MANIFEST.append({"id": f"{c.instr}/{c.stem}", "path": str(path.relative_to(REPO)), "class": c.klass,
                        "soft": False, "family": c.family, "tuple": c.tuple, "policy": c.policy, "variant": "",
                        "dst": c.dst, "old": {}, "note": c.note})


def fam_descriptors():
    for desc, stem in sorted(descriptors().items(), key=lambda kv: kv[1]):
        dt = Z.decode_descriptor(desc)
        n = dt.group if dt is not None else 1
        words = [((k + 1) * 0x9E3779B1 + 0x51) & 0xFFFFFFFF for k in range(16 * n)]
        if dt is not None:
            c = P.case("mmov.m.m", f"desc-{stem}", {"md": 8, "ms": 4}, "A", "descriptor", "relop_boundary_hit",
                       f"descriptor 0x{desc:08x}: {dt.name} is a standard datatype, accepted")
        else:
            c = P.case("mmov.m.m", f"desc-{stem}", {"md": 8, "ms": 4}, "U", "descriptor", "relop_boundary_hit",
                       f"descriptor 0x{desc:08x}: not a listed standard encoding, amestatus.UN")
        c.types["m4"] = f"0x{desc:08x}"
        c.types["m8"] = f"0x{desc:08x}"
        for r in range(n):
            c.tile(4 + r, words[16 * r:16 * r + 16])
            c.tile(8 + r, [0xDEADBEEF] * 16)
        for r in range(n):
            c.want(8 + r, words[16 * r:16 * r + 16] if dt is not None else [0xDEADBEEF] * 16)
        p1.dst_regs(c, 8, n)
        c.csrs(amestatus=0 if dt is not None else 1)
        emit_probing_unsupported(c, dt is None)


# --------------------------------------------------------------------------
# 2. Int128 / Uint128 -> FP at the ties
# --------------------------------------------------------------------------
TIE32 = 2 ** 40 + 2 ** 17 + 2 ** 16                 # halfway between two FP32 numbers, odd lower neighbour
TIE32E = 2 ** 40 + 2 ** 18 + 2 ** 16                # halfway, EVEN lower neighbour: tells ties-to-even from ties-away
V60 = 2 ** 62 + 2 ** 39 + 2 ** 38 + 1               # 63 significant bits: inexact in FP32 and FP64
TIE64 = 2 ** 72 + 2 ** 21 + 2 ** 19                 # halfway between two FP64 numbers, odd lower neighbour
TIE64E = 2 ** 72 + 2 ** 22 + 2 ** 19                # halfway, even lower neighbour
EPS64 = 2 ** 63 + 2 ** 40 + 2 ** 39 - 1             # 64 significant bits, 2**-40 ulp below an FP32 tie (long double exact)
TIE16 = 2 ** 12 + 2 ** 2 + 2                        # halfway between two FP16 numbers, odd / even lower neighbour
TIE16E = 2 ** 12 + 2 ** 3 + 2
WIDE = [TIE32, TIE32 + 1, TIE32 - 1, TIE32E, TIE32E + 1, TIE32E - 1, V60, V60 + 1, TIE64, TIE64 + 2 ** 12, TIE64 - 2 ** 12,
        TIE64E, TIE64E + 2 ** 12, TIE64E - 2 ** 12, EPS64, TIE16, TIE16E, 2 ** 63, 2 ** 100 + 2 ** 77 + 2 ** 76, 0, 1]


def fam_wide_to_fp():
    I, F = integer, fp
    for src in (I(128), I(128, False)):
        for dst_base in ("fp32", "fp64", "fp16"):
            for rnd in range(6):
                dst = F(dst_base, rnd)
                nsq = max(src.pack_factor, dst.pack_factor)
                lay = p1.layout(src, dst, nsq)
                if lay is None:
                    continue
                if src.signed:
                    pool = WIDE + [-v for v in WIDE if v]
                else:
                    pool = WIDE + [2 ** 127 - 2 ** 100, 2 ** 127 - 2 ** 100 - 2 ** 64]   # <= 64 significant bits as well
                elems = [raw(v, src) for v in P.cyc(pool, 16 * nsq)]
                outs, flags, _ = p1.converted(elems, src, dst)
                s_base, d_base = lay
                c = P.case("mconv.ew", f"ties-{src.name}-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv",
                           "relop_boundary_hit", f"{src.name} -> {dst.name}: values with <= 64 significant bits at the ties")
                p1.put(c, s_base, src, elems, nsq)
                nregs = p1.put(c, d_base, dst, p1.sentinels(dst, 16 * nsq), nsq)
                p1.want(c, d_base, dst, outs, nsq)
                p1.dst_regs(c, d_base, nregs)
                c.csrs(amestatus=0, amefflags=flags, amexsat=0)
                P.emit(c)


# --------------------------------------------------------------------------
# 3. FP64 -> FP16 next to a tie
# --------------------------------------------------------------------------
def fam_near_tie():
    e = 2.0 ** -51
    pool = [1 + 2.0 ** -11 + e, 1 + 2.0 ** -11 - e, 2 + 2.0 ** -10 + 2 * e, 2 + 2.0 ** -10 - 2 * e,
            0.5 + 2.0 ** -12 + e / 2, 0.5 + 2.0 ** -12 - e / 2, 1 + 2.0 ** -10 + 2.0 ** -11 + 2 * e,
            1 + 2.0 ** -10 + 2.0 ** -11 - 2 * e, 1 - 2.0 ** -12 + e / 2, 1 - 2.0 ** -12 - e / 2,
            4 + 2.0 ** -9 + 4 * e, 4 + 2.0 ** -9 - 4 * e, 1 + 2.0 ** -11 + 3 * e, 1 + 2.0 ** -11 + e / 2,
            1 + 2.0 ** -11 - e / 2, 1 + 2.0 ** -11 + e / 4, 1.5 + 2.0 ** -11 + e, 1.5 + 2.0 ** -11 - e]
    src, nsq = fp("fp64"), 2
    for rnd in range(6):
        dst = fp("fp16", rnd)
        elems = [raw(v, src) for v in P.cyc(pool, 16 * nsq)]
        outs, flags, _ = p1.converted(elems, src, dst)
        s_base, d_base = p1.layout(src, dst, nsq)
        c = P.case("mconv.ew", f"near-tie-fp64-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv",
                   "near_epsilon", f"FP64 -> {dst.name}: values within half an FP32 ulp of an FP16 tie")
        p1.put(c, s_base, src, elems, nsq)
        nregs = p1.put(c, d_base, dst, p1.sentinels(dst, 16 * nsq), nsq)
        p1.want(c, d_base, dst, outs, nsq)
        p1.dst_regs(c, d_base, nregs)
        c.csrs(amestatus=0, amefflags=flags, amexsat=0)
        P.emit(c)


def main() -> int:
    families = {"descriptors": fam_descriptors, "wide-to-fp": fam_wide_to_fp, "near-tie": fam_near_tie}
    wanted = sys.argv[1:] or list(families)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in wanted:
        before = len(p1.MANIFEST)
        families[name]()
        print(f"{name:12} {len(p1.MANIFEST) - before:5} cases")
    with (OUT / "manifest.jsonl").open("w", encoding="utf-8") as stream:
        for m in p1.MANIFEST:
            stream.write(json.dumps(m, ensure_ascii=False) + "\n")
    counts = {}
    for m in p1.MANIFEST:
        key = (m["id"].split("/")[0], m["family"], m["class"])
        counts[key] = counts.get(key, 0) + 1
    print("total", len(p1.MANIFEST))
    for k, v in sorted(counts.items()):
        print("  ", k, v)
    return 0


if __name__ == "__main__":
    sys.exit(main())
