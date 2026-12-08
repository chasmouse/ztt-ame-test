#!/usr/bin/env python3
"""Generate the P1 data-type coverage matrix: one harness case per
(instruction, datatype tuple) plus a manifest for the report tool.

Two kinds of cases:

  A  accepted-or-UN probe.  Expects the result the specification defines for
     the tuple with amestatus.UN clear.  PASS = supported and correct.
     amestatus.UN set with every destination register unchanged = unsupported,
     which Ztt allows (2.4.4: the supported set is discovered by probing UN).
     Anything else is a bug candidate.
  U  UN required.  For tuples the specification explicitly rules out (for
     example mfrint with an integer operand, or a broadcast of a packed
     datatype).  Expects amestatus.UN set and every destination register
     unchanged, so the harness itself judges it.  ``soft`` marks a tuple the
     spec merely leaves optional, where acceptance is an implementation choice
     rather than a bug.

Expectations come from model/ztt.py or from an explicit hand formula that is
cross-checked against the model; never from the simulator.

    python3 gen/p1_generate.py             # (re)writes cases/p1/**.json + manifest.jsonl
"""
from __future__ import annotations

import json
import sys

from common import REPO, desc, fp, integer, raw, write_json, ztt as Z

OUT = REPO / "cases/p1"
N = Z.N                                   # 4
SENT = 0xFFFFFFFF                         # a destination that was not written stays all ones
FP_TYPES = ("fp16", "bf16", "fp32", "fp64", "e4m3", "e5m2")
INT_TYPES = [(b, s) for b in (4, 8, 16, 32, 64, 128) for s in (True, False)]
MANIFEST: list[dict] = []


# --------------------------------------------------------------------------
# case builder
# --------------------------------------------------------------------------
class Case:
    def __init__(self, instr, stem, fields, klass, family, tuple_desc, soft=False, note=""):
        self.instr, self.stem, self.fields = instr, stem, fields
        self.klass, self.family, self.tuple, self.soft, self.note = klass, family, tuple_desc, soft, note
        self.types: dict[str, str] = {}
        self.tiles: dict[str, list[str]] = {}
        self.expect: dict = {}
        self.old: dict[str, list[str]] = {}      # words of every placed M register before the target
        self.dst: list[str] = []
        self.before: list = []
        self.after: list = []
        self.registers: dict = {}

    def type(self, reg, dt):
        self.types[f"m{reg}" if isinstance(reg, int) else reg] = desc(dt)

    def tile(self, reg, words):
        w = [f"0x{int(x) & 0xFFFFFFFF:08x}" for x in words]
        self.tiles[f"m{reg}"] = w
        self.old[f"m{reg}"] = w

    def want(self, reg, words):
        self.expect[f"m{reg}"] = [f"0x{int(x) & 0xFFFFFFFF:08x}" for x in words]

    def csrs(self, **kw):
        self.expect.update(kw)

    def helper(self, when, mnemonic, **fields):
        (self.before if when == "before" else self.after).append([mnemonic, fields])

    def emit(self):
        case = {"instruction": self.instr, "fields": self.fields}
        for key in ("types", "tiles", "registers", "before", "after", "expect"):
            value = getattr(self, key)
            if value:
                case[key] = value
        path = write_json(OUT / self.instr / f"{self.stem}.json", case)
        MANIFEST.append({"id": f"{self.instr}/{self.stem}", "path": str(path.relative_to(REPO)),
                         "class": self.klass, "soft": self.soft, "family": self.family,
                         "tuple": self.tuple, "dst": self.dst, "old": {r: self.old[r] for r in self.dst},
                         "note": self.note})


def words_of(dt, elements, nregs):
    return Z.elements_to_words([int(e) for e in elements], dt, nregs)


def put(c: Case, base, dt, elements, nsq=1):
    """Place ``nsq`` logical squares (square-major, row-major) of raw ``elements``
    in the M-register group starting at ``base``.  Returns the register count."""
    nregs = Z.span_registers(dt, nsq)
    words = words_of(dt, elements, nregs)
    for r in range(nregs):
        if r == 0 or dt.group == 1:      # a wide group has one datatype, held by its base register
            c.type(base + r, dt)         # (msettyp on any other register of the group is Illegal)
        c.tile(base + r, words[16 * r:16 * r + 16])
    return nregs


def want(c: Case, base, dt, elements, nsq=1):
    nregs = Z.span_registers(dt, nsq)
    words = words_of(dt, elements, nregs)
    for r in range(nregs):
        c.want(base + r, words[16 * r:16 * r + 16])
    return nregs


def dst_regs(c: Case, base, nregs):
    c.dst.extend(f"m{base + r}" for r in range(nregs))


def aligned(base, group):
    return (base + group - 1) // group * group


def src_base(dt):
    return aligned(1, dt.group)


def layout(src, dst, nsq):
    """Source base, destination base; None when the operand spans do not fit."""
    s_base = src_base(src)
    s_regs = Z.span_registers(src, nsq)
    d_base = aligned(s_base + s_regs + 1, max(dst.group, 1))
    d_regs = Z.span_registers(dst, nsq)
    if d_base + d_regs > 32:
        return None
    return s_base, d_base


# --------------------------------------------------------------------------
# value sets
# --------------------------------------------------------------------------
def _exact(x, dt):
    """Raw bits of a number exactly representable in ``dt`` (else None)."""
    num, den = x.as_integer_ratio()
    r, flags = Z.round_to_fp(num < 0, abs(num), -(den.bit_length() - 1), dt)
    return None if flags else r


def fp_specials(dt):
    top = (1 << dt.expw) - 1
    s = [0, 1 << (dt.bits - 1)]                                    # +0, -0
    if dt.inf:
        s += [Z.infinity(dt), Z.infinity(dt, True)]
    else:                                                          # E4M3 has no infinity
        s += [Z.fp_from_parts(False, top, (1 << dt.frac) - 2, dt),
              Z.fp_from_parts(True, top, (1 << dt.frac) - 2, dt)]
    snan = Z.fp_from_parts(False, top, 1, dt) if dt.base != "e4m3" else Z.fp_from_parts(False, top, 4, dt)
    s += [Z.canonical_nan(dt), snan]                               # quiet NaN, signalling NaN
    s += [Z.max_finite(dt), Z.max_finite(dt, True), Z.fp_from_parts(False, 1, 0, dt),
          Z.min_subnormal(dt), Z.min_subnormal(dt, True)]
    third = Z.round_to_fp(False, 2 ** 60 // 3, -60, dt)[0]
    tiny = Z.round_to_fp(False, 1, -20, dt)
    if tiny[1]:                                                    # 2^-20 underflows in FP8
        tiny = (Z.round_to_fp(False, 3, 1 - dt.bias - dt.frac, dt)[0], 0)
    s += [raw(1, dt), raw(-1, dt), _exact(1.0 + 2.0 ** -dt.frac, dt), third, tiny[0]]
    return s


def fp_values(dt, count):
    """``count`` raw values of ``dt``: 16 specials, then more normals and
    subnormals, then evenly spaced encodings."""
    vals = fp_specials(dt)
    min_sub_e = 1 - dt.bias - dt.frac
    pool = [1.5, -1.5, 0.5, -0.5, 2.5, -2.5, 2.0, -2.0, 4.0, -4.0, 0.75, -0.75, 1.25, -1.25,
            0.125, 6.0, 10.0, 100.0, 1024.0, -1024.0, 0.001953125, 0.0078125, 32768.0, 0.015625,
            -(1.0 + 2.0 ** -dt.frac), 1.0 - 2.0 ** -dt.frac]
    pool += [("sub", k) for k in (3, 5, 7)]
    for x in pool:
        if len(vals) >= count:
            break
        r = Z.round_to_fp(False, x[1], min_sub_e, dt)[0] if isinstance(x, tuple) else _exact(x, dt)
        if r is not None:
            vals.append(r)
    for num, den in ((1, 5), (-1, 3), (2, 3), (-1, 7), (1, 9), (1, 10)):
        if len(vals) < count:
            vals.append(Z.round_to_fp(num < 0, abs(num) * 2 ** 60 // den, -60, dt)[0])
    k = 0
    while len(vals) < count:                                       # spread pseudo-random encodings
        r = ((k + 1) * 2654435761 + 0x1234) & ((1 << dt.bits) - 1)
        k += 1
        if Z.fp_classify(r, dt) == "nan":                          # keep NaNs out of the spread
            r = (r & ~(((1 << dt.expw) - 1) << dt.frac)) | (1 << dt.frac)
        vals.append(r)
    return vals[:count]


def int_values(dt, count):
    lo, hi = Z.int_range(dt)
    if dt.signed:
        vals = [0, 1, -1, hi, lo, hi - 1, lo + 1, 2, -2, hi // 2, lo // 2, 3, -3, hi - 7, lo + 7,
                -4, 4, 5, -5, hi // 4, lo // 4, 6, -6, 7, -7, hi // 8, lo // 8, 8, -8, 9, -9,
                hi // 16, lo // 16]
    else:
        vals = [0, 1, hi, hi - 1, 2, hi // 2, 3, hi // 2 + 1, 4, hi - 2, hi // 4, 5, 7, hi // 8, 8, 9,
                16, hi // 16, 6, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 22, 23]
    vals = [raw(v, dt) for v in vals]
    k = 0
    while len(vals) < count:
        vals.append(((k + 1) * 0x9E3779B97F4A7C15 + 7) & ((1 << dt.bits) - 1))
        k += 1
    return vals[:count]


def values(dt, count):
    return fp_values(dt, count) if dt.kind == "fp" else int_values(dt, count)


def pattern(dt, count):
    """Distinct finite non-NaN raw patterns, for pure moves and broadcasts."""
    out = []
    for k in range(count):
        if dt.kind == "int":
            out.append(((k + 1) * 0x9E3779B97F4A7C15 + 0x0503) & ((1 << dt.bits) - 1))
        else:
            top = (1 << dt.expw) - 1
            out.append(Z.fp_from_parts(k & 1, 1 + (k * 5) % (top - 1), ((k * 0x9E37) % (1 << dt.frac)) | 1, dt))
    return out


def sentinels(dt, count):
    return [(1 << dt.bits) - 1] * count


def hexwords(words):
    return [f"0x{int(w) & 0xFFFFFFFF:08x}" for w in words]


# --------------------------------------------------------------------------
# datatype variants
# --------------------------------------------------------------------------
def fp_dst_variants(names=FP_TYPES):
    return [fp(n, r) for n in names for r in range(6)]


def int_dst_variants(sizes=(4, 8, 16, 32, 64, 128), sat_modes=(False, True)):
    return [integer(b, s, sat, r) for b in sizes for s in (True, False) for sat in sat_modes for r in range(4)]


def src_types():
    return [fp(n) for n in FP_TYPES] + [integer(b, s) for b, s in INT_TYPES]


def packed_types():
    return [fp(n) for n in ("fp16", "bf16", "e4m3", "e5m2")] + [integer(b, s) for b in (4, 8, 16) for s in (True, False)]


def nonpacked_types():
    return [fp("fp32"), fp("fp64")] + [integer(b, s) for b in (32, 64, 128) for s in (True, False)]


# --------------------------------------------------------------------------
# families
# --------------------------------------------------------------------------
def fam_mconv():
    for src in src_types():
        for dst in fp_dst_variants() + int_dst_variants():
            nsq = max(src.pack_factor, dst.pack_factor)
            lay = layout(src, dst, nsq)
            if lay is None:
                continue
            s_base, d_base = lay
            elems = values(src, 16 * nsq)
            outs, flags, sat = [], 0, 0
            for e in elems:
                o, f = Z.convert(e, src, dst)
                outs.append(o)
                flags |= f & 0x1F
                sat |= f & Z.SAT
            c = Case("mconv.ew", f"{src.name}-to-{dst.name}", {"md": d_base, "ms1": s_base},
                     "A", "mconv", f"{src.name} -> {dst.name}")
            put(c, s_base, src, elems, nsq)
            n = put(c, d_base, dst, sentinels(dst, 16 * nsq), nsq)
            want(c, d_base, dst, outs, nsq)
            dst_regs(c, d_base, n)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            c.emit()


def fam_mfrint():
    for op in "mnpz":
        instr = f"mfrint{op}.ew"
        for s in src_types():
            for d in src_types():
                nsq = max(s.pack_factor, d.pack_factor)
                lay = layout(s, d, nsq)
                if lay is None:
                    continue
                s_base, d_base = lay
                both_fp = s.kind == "fp" and d.kind == "fp"
                c = Case(instr, f"{s.name}-to-{d.name}", {"md": d_base, "ms1": s_base},
                         "A" if both_fp else "U", "mfrint", f"{s.name} -> {d.name}")
                put(c, s_base, s, values(s, 16 * nsq), nsq)
                n = put(c, d_base, d, sentinels(d, 16 * nsq), nsq)
                dst_regs(c, d_base, n)
                if both_fp:
                    outs, flags = [], 0
                    for e in values(s, 16 * nsq):
                        o, f = Z.frint(e, s, d, op)
                        outs.append(o)
                        flags |= f & 0x1F
                    want(c, d_base, d, outs, nsq)
                    c.csrs(amestatus=0, amefflags=flags, amexsat=0)
                else:
                    c.note = "6.2.2: mfrint requires floating-point source and destination"
                    want(c, d_base, d, sentinels(d, 16 * nsq), nsq)
                    c.csrs(amestatus=1, amefflags=0, amexsat=0)
                c.emit()


def slot_old(f, dt, skip):
    """Old content of a packed register: a distinct code per (slot, element);
    the selected slot ``skip`` is overwritten anyway."""
    mask = (1 << dt.bits) - 1
    return [((k * 0x1100 + 0x100 + j + 1) & mask) if k != skip else (j & mask)
            for k in range(f) for j in range(16)]


def converted(elems, src, dst):
    outs, flags, sat = [], 0, 0
    for e in elems:
        o, f = Z.convert(e, src, dst)
        outs.append(o)
        flags |= f & 0x1F
        sat |= f & Z.SAT
    return outs, flags, sat


def fam_mpack():
    dsts = fp_dst_variants(("fp16", "bf16", "e4m3", "e5m2")) + int_dst_variants((4, 8, 16))
    for dst in dsts:
        f, slot = dst.pack_factor, dst.pack_factor // 2
        for src in nonpacked_types():
            elems = values(src, 16)
            outs, flags, sat = converted(elems, src, dst)
            old = slot_old(f, dst, slot)
            new = old[:]
            new[slot * 16:(slot + 1) * 16] = outs
            c = Case("mpack.ew.x", f"{src.name}-to-{dst.name}", {"md": 8, "rs1": 10, "ms2": src_base(src)},
                     "A", "mpack", f"{src.name} -> {dst.name}, slot {slot} of {f}")
            c.registers = {"a0": slot}
            put(c, src_base(src), src, elems)
            put(c, 8, dst, old, f)
            want(c, 8, dst, new, f)
            dst_regs(c, 8, 1)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            c.emit()
    for name, d, s in (("dest-not-packed", integer(32), fp("fp32")),          # 6.92
                       ("source-packed", fp("fp16"), fp("fp16")),
                       ("dest-and-source-unit", integer(64), integer(32))):
        nsq = max(d.pack_factor, s.pack_factor)
        s_base, d_base = layout(s, d, nsq)
        c = Case("mpack.ew.x", f"U-{name}", {"md": d_base, "rs1": 10, "ms2": s_base}, "U", "mpack",
                 f"{s.name} -> {d.name}", note="6.92: md must be packed and ms2 non-packed")
        c.registers = {"a0": 0}
        put(c, s_base, s, values(s, 16 * nsq), nsq)
        n = put(c, d_base, d, sentinels(d, 16 * nsq), nsq)
        want(c, d_base, d, sentinels(d, 16 * nsq), nsq)
        dst_regs(c, d_base, n)
        c.csrs(amestatus=1, amefflags=0, amexsat=0)
        c.emit()


def fam_munpack():
    srcs = [fp(n) for n in ("fp16", "bf16", "e4m3", "e5m2")] + [integer(b, s) for b in (4, 8, 16) for s in (True, False)]
    dsts = fp_dst_variants(("fp32", "fp64")) + int_dst_variants((32, 64, 128))
    for src in srcs:
        f, slot = src.pack_factor, src.pack_factor // 2
        elems = values(src, 16)
        for dst in dsts:
            outs, flags, sat = converted(elems, src, dst)
            src_reg = slot_old(f, src, slot)
            src_reg[slot * 16:(slot + 1) * 16] = elems
            s_base = 8
            d_base = aligned(1, max(dst.group, 1))
            c = Case("munpack.ew.x", f"{src.name}-to-{dst.name}", {"md": d_base, "rs1": 10, "ms2": s_base},
                     "A", "munpack", f"{src.name}, slot {slot} of {f} -> {dst.name}")
            c.registers = {"a0": slot}
            n = put(c, d_base, dst, sentinels(dst, 16))
            put(c, s_base, src, src_reg, f)
            want(c, d_base, dst, outs)
            want(c, s_base, src, src_reg, f)                       # the source must be preserved
            dst_regs(c, d_base, n)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            c.emit()
    for name, d, s in (("source-not-packed", fp("fp32"), fp("fp32")),        # 6.138
                       ("dest-packed", fp("fp16"), fp("fp16")),
                       ("dest-and-source-unit", integer(32), integer(64))):
        nsq = max(d.pack_factor, s.pack_factor)
        s_base, d_base = layout(s, d, nsq)
        c = Case("munpack.ew.x", f"U-{name}", {"md": d_base, "rs1": 10, "ms2": s_base}, "U", "munpack",
                 f"{s.name} -> {d.name}", note="6.138: ms2 must be packed and md non-packed")
        c.registers = {"a0": 0}
        put(c, s_base, s, values(s, 16 * nsq), nsq)
        n = put(c, d_base, d, sentinels(d, 16 * nsq), nsq)
        want(c, d_base, d, sentinels(d, 16 * nsq), nsq)
        dst_regs(c, d_base, n)
        c.csrs(amestatus=1, amefflags=0, amexsat=0)
        c.emit()


MISMATCH = (("fp16-vs-bf16", fp("fp16"), fp("bf16")),
            ("fp16-rne-vs-rtz", fp("fp16"), fp("fp16", 1)),
            ("i32-vs-u32", integer(32), integer(32, False)),
            ("f32-vs-i32", fp("fp32"), integer(32)),
            ("fp16-vs-f32", fp("fp16"), fp("fp32")),
            ("f64-vs-f32", fp("fp64"), fp("fp32")))


def fam_mmov_mm():
    for dt in fp_dst_variants() + [integer(b, s) for b, s in INT_TYPES]:
        f, g = dt.pack_factor, dt.group              # one register (group) holds f squares
        elems = pattern(dt, 16 * f)
        c = Case("mmov.m.m", dt.name, {"md": 8, "ms": src_base(dt)}, "A", "mmov.m.m", f"{dt.name} -> {dt.name}")
        put(c, src_base(dt), dt, elems, f)
        n = put(c, 8, dt, sentinels(dt, 16 * f), f)
        want(c, 8, dt, elems, f)
        dst_regs(c, 8, n)
        c.csrs(amestatus=0)
        c.emit()
    for name, s, d in MISMATCH + (("i32-vs-i32sat", integer(32), integer(32, True, True)),):
        c = Case("mmov.m.m", f"U-{name}", {"md": 8, "ms": src_base(s)}, "U", "mmov.m.m",
                 f"{s.name} -> {d.name}", note="6.61: datatypes of ms and md must match")
        put(c, src_base(s), s, pattern(s, 16 * s.pack_factor), s.pack_factor)
        n = put(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
        want(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
        dst_regs(c, 8, n)
        c.csrs(amestatus=1, amefflags=0, amexsat=0)
        c.emit()


def fam_mmov_am():
    """mmov.a.m acc, ms : acc <- M (target), then read acc back with mmov.m.a."""
    for dt in fp_dst_variants() + [integer(b, s) for b, s in INT_TYPES]:
        g, f = dt.group, dt.pack_factor
        elems = pattern(dt, 16 * f)
        c = Case("mmov.a.m", dt.name, {"acc": 0, "ms": src_base(dt)}, "A", "mmov.a.m", f"M {dt.name} -> acc")
        c.type("acc0", dt)
        put(c, src_base(dt), dt, elems, f)
        n = put(c, 8, dt, sentinels(dt, 16 * f), f)
        c.helper("after", "mmov.m.a", md=8, acc=0)
        want(c, 8, dt, elems, f)
        dst_regs(c, 8, n)
        c.csrs(amestatus=0)
        c.emit()
    for name, s, d in MISMATCH:
        q = pattern(d, 16 * d.pack_factor)                 # acc content before the target
        p_base = aligned(src_base(d) + Z.span_registers(d, d.pack_factor) + 1, max(s.group, 1))
        c = Case("mmov.a.m", f"U-{name}", {"acc": 0, "ms": p_base}, "U", "mmov.a.m",
                 f"M {s.name} -> acc {d.name}", note="6.60: datatypes of ms and acc must match")
        c.type("acc0", d)
        put(c, src_base(d), d, q, d.pack_factor)
        put(c, p_base, s, pattern(s, 16 * s.pack_factor), s.pack_factor)
        n = put(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
        c.helper("before", "mmov.a.m", acc=0, ms=src_base(d))        # acc <- Q
        c.helper("after", "mmov.m.a", md=8, acc=0)                   # read acc back: still Q
        want(c, 8, d, q, d.pack_factor)
        dst_regs(c, 8, n)
        c.csrs(amestatus=1, amefflags=0, amexsat=0)
        c.emit()


def fam_mmov_ma():
    """mmov.m.a md, acc : acc is loaded with mmov.a.m before the target."""
    for dt in fp_dst_variants() + [integer(b, s) for b, s in INT_TYPES]:
        g, f = dt.group, dt.pack_factor
        elems = pattern(dt, 16 * f)
        c = Case("mmov.m.a", dt.name, {"md": 8, "acc": 0}, "A", "mmov.m.a", f"acc {dt.name} -> M")
        c.type("acc0", dt)
        put(c, src_base(dt), dt, elems, f)
        n = put(c, 8, dt, sentinels(dt, 16 * f), f)
        c.helper("before", "mmov.a.m", acc=0, ms=src_base(dt))
        want(c, 8, dt, elems, f)
        dst_regs(c, 8, n)
        c.csrs(amestatus=0)
        c.emit()
    for name, s, d in MISMATCH:
        c = Case("mmov.m.a", f"U-{name}", {"md": 8, "acc": 0}, "U", "mmov.m.a",
                 f"acc {s.name} -> M {d.name}", note="6.59: datatypes of acc and md must match")
        c.type("acc0", s)
        put(c, src_base(s), s, pattern(s, 16 * s.pack_factor), s.pack_factor)
        c.helper("before", "mmov.a.m", acc=0, ms=src_base(s))
        n = put(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
        want(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
        dst_regs(c, 8, n)
        c.csrs(amestatus=1, amefflags=0, amexsat=0)
        c.emit()


def fam_bcast():
    for instr, axis in (("mcolbcast.ew.x", "col"), ("mrowbcast.ew.x", "row")):
        idx = 2
        for dt in fp_dst_variants(("fp32", "fp64")) + [integer(b, s) for b in (32, 64, 128) for s in (True, False)]:
            g = dt.group
            elems = pattern(dt, 16)
            out = [elems[Z.square_index(i, idx) if axis == "col" else Z.square_index(idx, j)]
                   for i in range(N) for j in range(N)]
            c = Case(instr, dt.name, {"md": 8, "rs1": 10, "ms2": src_base(dt)}, "A", "bcast", f"{instr} {dt.name}")
            c.registers = {"a0": idx}
            put(c, src_base(dt), dt, elems)
            n = put(c, 8, dt, sentinels(dt, 16))
            want(c, 8, dt, out)
            dst_regs(c, 8, n)
            c.csrs(amestatus=0)
            c.emit()
        probes = [(dt.name, dt, dt, "6.24/6.106: packed datatypes are unsupported") for dt in packed_types()]
        probes += [("mismatch-fp32-rne-vs-rtz", fp("fp32"), fp("fp32", 1), "source and destination descriptors must be identical"),
                   ("mismatch-fp32-vs-i32", fp("fp32"), integer(32), "source and destination descriptors must be identical"),
                   ("mismatch-i32-vs-u32", integer(32), integer(32, False), "source and destination descriptors must be identical"),
                   ("mismatch-f64-vs-f32", fp("fp64"), fp("fp32"), "source and destination descriptors must be identical")]
        for name, s, d, note in probes:
            c = Case(instr, f"U-{name}", {"md": 8, "rs1": 10, "ms2": src_base(s)}, "U", "bcast",
                     f"{instr} {s.name} -> {d.name}", note=note)
            c.registers = {"a0": idx}
            put(c, src_base(s), s, pattern(s, 16 * s.pack_factor), s.pack_factor)
            n = put(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
            want(c, 8, d, sentinels(d, 16 * d.pack_factor), d.pack_factor)
            dst_regs(c, 8, n)
            c.csrs(amestatus=1, amefflags=0, amexsat=0)
            c.emit()


FAMILIES = {"mconv": fam_mconv, "mfrint": fam_mfrint, "mpack": fam_mpack, "munpack": fam_munpack,
            "mmov.m.m": fam_mmov_mm, "mmov.a.m": fam_mmov_am, "mmov.m.a": fam_mmov_ma,
            "bcast": fam_bcast}


def main():
    wanted = sys.argv[1:] or list(FAMILIES)
    keep = []
    path = OUT / "manifest.jsonl"
    if path.exists():
        keep = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
                and json.loads(line)["family"] not in wanted]
    for name in wanted:
        before = len(MANIFEST)
        FAMILIES[name]()
        print(f"{name:10} {len(MANIFEST) - before:5} cases")
    with path.open("w", encoding="utf-8") as stream:
        for line in keep:
            stream.write(line + "\n")
        for m in MANIFEST:
            stream.write(json.dumps(m, ensure_ascii=False) + "\n")
    counts: dict = {}
    for m in MANIFEST:
        counts[(m["family"], m["class"])] = counts.get((m["family"], m["class"]), 0) + 1
    print("total", len(MANIFEST), "|", ", ".join(f"{f}:{k}={v}" for (f, k), v in sorted(counts.items())))


if __name__ == "__main__":
    main()
