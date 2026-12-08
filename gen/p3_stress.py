#!/usr/bin/env python3
"""Generate the stress cases of the mutation campaign (tier T3) from the 21 value
policies of MutaKernel_v2 (src/stress/policy_bank.py), plus boundary cases for
every index-like operand.

How a policy is transferred
  A policy in MutaKernel_v2 replaces the values of a float tensor while keeping
  shape and dtype (``_apply_to_tensor``); here it replaces the *raw element
  values of one Ztt datatype*, again keeping the operand shape (16 elements per
  logical square) and the datatype tuple.  The numeric intent is kept (large
  magnitudes, near-overflow, ties at .5, heavy head / tail, one extreme among
  zeros, ...) and expressed with exactly representable bit patterns of the
  datatype; integer datatypes get the analogous integer values.  Policies that
  only make sense for float input (denormals, near-epsilon) are mapped to their
  integer analogue.  Operands that are indices rather than values (mpack /
  munpack slot, broadcast index, mmove position) take the boundary values that
  ``relop_boundary_hit`` and ``boundary_last_element`` stand for, as defined by
  the specification (low bits of the scalar, higher bits ignored; an
  out-of-range broadcast index raises Illegal Instruction).

Oracles
  A  specification-level: expectations from model/ztt.py exactly as in P1.
  T  a trap is the expected result (Illegal Instruction).
  U  amestatus.UN with no destination write.

    python3 gen/p3_stress.py            # (re)writes cases/p3-stress/**.json + manifest.jsonl
"""
from __future__ import annotations

import json
import sys

from common import REPO, fp, integer, raw, write_json, ztt as Z  # noqa: F401
import p1_generate as p1

p1.OUT = REPO / "cases" / "p3-stress"
p1.MANIFEST = []
N = Z.N
POLICIES = ["large_magnitude", "near_overflow", "near_zero", "denormals", "all_negative", "all_positive",
            "mixed_extremes", "alternating_sign", "sparse", "uniform_constant", "structured_ramp",
            "boundary_last_element", "head_heavy", "tail_heavy",
            "relop_boundary_hit", "extreme_magnitude", "near_epsilon", "reduction_adversarial",
            "init_sensitive", "dense_nonzero", "sparse_extreme"]
LAYOUT_POLICIES = ["structured_ramp", "dense_nonzero", "boundary_last_element", "head_heavy", "tail_heavy",
                   "sparse_extreme", "sparse", "init_sensitive", "mixed_extremes", "large_magnitude"]


# --------------------------------------------------------------------------
# case plumbing (same builder as P1, plus expect_trap / policy tags)
# --------------------------------------------------------------------------
def case(instr, stem, fields, klass, family, policy, tuple_desc):
    c = p1.Case(instr, stem, fields, klass, family, tuple_desc)
    c.policy, c.variant, c.trap = policy, "", None
    return c


def emit(c):
    data = {"instruction": c.instr, "fields": c.fields}
    if c.trap is not None:
        data["expect_trap"] = c.trap
    for key in ("types", "tiles", "registers", "before", "after"):
        value = getattr(c, key)
        if value:
            data[key] = value
    if c.trap is None and c.expect:
        data["expect"] = c.expect
    path = write_json(p1.OUT / c.instr / f"{c.stem}.json", data)
    p1.MANIFEST.append({"id": f"{c.instr}/{c.stem}", "path": str(path.relative_to(REPO)), "class": c.klass,
                        "soft": False, "family": c.family, "tuple": c.tuple, "policy": c.policy,
                        "variant": c.variant, "dst": c.dst, "old": {r: c.old[r] for r in c.dst if r in c.old},
                        "note": c.note})
    return c


def cyc(xs, n):
    return [xs[k % len(xs)] for k in range(n)]


def vals(policy, dt, n):
    """``n`` raw values of datatype ``dt`` following ``policy``."""
    if dt.kind == "int":
        return _int(policy, dt, n)
    mx, mn = Z.max_finite(dt), Z.min_subnormal(dt)
    emax, emin = (1 << (dt.expw - 1)) - 1, 1 - dt.bias
    p2 = lambda k, m=1, neg=False: Z.round_to_fp(neg, m, k, dt)[0]            # m * 2**k
    sub = lambda m, neg=False: Z.round_to_fp(neg, m, emin - dt.frac, dt)[0]   # m * min subnormal
    big = lambda k: p2(emax - k)
    R = lambda xs: [raw(x, dt) for x in xs]
    quarter = max(1, n // 4)
    xs = {
        "large_magnitude": [big(0), big(1), big(2), -big(0), big(3), -big(1), big(4), -big(2)],
        "near_overflow": [big(2), -big(2), big(1), -big(1), big(3), -big(3), big(4), big(5)],
        "near_zero": [p2(emin), -p2(emin), p2(emin, 3), p2(emin, 5, True), p2(emin, 7), -p2(emin, 9), p2(emin, 11), p2(emin, 13, True)],
        "denormals": [sub(1), sub(1, True), sub(3), sub(5, True), sub(7), sub(9, True), sub((1 << dt.frac) - 1), sub((1 << dt.frac) - 1, True)],
        "all_negative": R([-1.5, -2.5, -100.5, -0.75, -1024.0, -1.25, -0.125, -6.0]),
        "all_positive": R([1.5, 2.5, 100.5, 0.75, 1024.0, 1.25, 0.125, 6.0]),
        "mixed_extremes": [big(4), -big(4), sub(1), big(5), -sub(1), big(6), sub(3), -big(3)],
        "alternating_sign": R([1.5, -2.5, 3.5, -4.5, 100.5, -0.75, 6.0, -1024.0]),
        "sparse": R([0, 0, 0, 1.5, 0, 0, 0, 0, 0, -2.5, 0, 0, 0, 0, 0, 0]),
        "uniform_constant": R([88.0]),
        "structured_ramp": R([k / 16 for k in range(n)]),
        "relop_boundary_hit": R([(-1) ** (k // 8) * ((k % 8) + 0.5) if k % 8 != 7 else (-1) ** (k // 8) * (k % 16)
                                 for k in range(n)]),
        "extreme_magnitude": p1.fp_specials(dt) + R([1.5, -2.5, 7.5, -7.5]),
        "near_epsilon": R([1 + 2.0 ** -dt.frac, 1 - 2.0 ** -(dt.frac + 1), 1.0, 0.5 + 2.0 ** -(dt.frac + 1),
                           2.0 - 2.0 ** -(dt.frac + 1), -(1 + 2.0 ** -dt.frac), 2.0 ** -dt.frac, -(1 - 2.0 ** -(dt.frac + 1))]),
        "reduction_adversarial": R([big(1), -big(1), 1.0, big(3), -big(3), -1.0, big(1), -big(1), 2.0, big(5), -big(5), -2.0]),
        "init_sensitive": R([100.0 + k for k in range(n)]),
        "boundary_last_element": [0] * (n - 1) + [big(2)],
        "head_heavy": [big(2) if k % 2 == 0 else -big(2) for k in range(quarter)] + [p2(-20)] * (n - quarter),
        "tail_heavy": [p2(-20)] * (n - quarter) + [big(2) if k % 2 == 0 else -big(2) for k in range(quarter)],
        "dense_nonzero": R([((k % 16) + 1.5) * (-1 if k % 3 == 0 else 1) for k in range(n)]),
        "sparse_extreme": [0] * (n - 1) + [Z.infinity(dt) if dt.inf else mx],
    }[policy]
    return cyc(xs, n)


def _int(policy, dt, n):
    lo, hi = Z.int_range(dt)
    top, mask = 1 << (dt.bits - 1), (1 << dt.bits) - 1
    half = top >> 1

    def s(x):                                     # any Python int -> a value of the datatype
        x &= mask
        return x if not dt.signed or x < top else x - (1 << dt.bits)
    quarter = max(1, n // 4)
    xs = {
        "large_magnitude": [hi, lo, hi - 1, lo + 1, hi // 2, lo // 2, hi // 4, lo // 4],
        "near_overflow": [hi // 4, lo // 4, hi // 2 + 1, lo // 2 - 1, hi // 8, lo // 8, hi // 3, lo // 3],
        "near_zero": [0, 1, -1, 2, -2, 3, -3, 1],
        "denormals": [0, 1, -1, 0, 2, 0, -2, 0],
        "all_negative": [-k for k in range(1, n + 1)],
        "all_positive": list(range(1, n + 1)),
        "mixed_extremes": [hi, 1, lo, 2, hi // 2, 3, lo // 2, 4],
        "alternating_sign": [1, -2, 3, -4, 100, -5, 6, -1000],
        "sparse": [0, 0, 0, 7, 0, 0, 0, 0, 0, -9, 0, 0, 0, 0, 0, 0],
        "uniform_constant": [88],
        "structured_ramp": list(range(n)),
        "relop_boundary_hit": [0, 1, 2, -1, top, top - 1, -top, -top + 1, half, half - 1, 3, -2, 7, -7, 15, -15],
        "extreme_magnitude": [lo, hi, lo + 1, hi - 1, -1, 1, 0, top, -top, half, lo + 2, hi - 2],
        "near_epsilon": [hi, hi - 1, top, top - 1, -top, -top + 1, lo + 1, 0, half, half + 1, 1, -1],
        "reduction_adversarial": [hi // 2, lo // 2, 1, hi // 8, lo // 8, -1, hi // 4, lo // 4, 2, -2, 3, -3],
        "init_sensitive": [k + 1 for k in range(n)],
        "boundary_last_element": [0] * (n - 1) + [hi],
        "head_heavy": [hi, lo, hi - 1, lo + 1] + [0] * (n - 4),
        "tail_heavy": [0] * (n - 4) + [hi, lo, hi - 1, lo + 1],
        "dense_nonzero": [(k + 1) if k % 3 else -(k + 1) for k in range(n)],
        "sparse_extreme": [0] * (n - 1) + [lo],
    }[policy]
    return [raw(s(x), dt) for x in cyc(xs, n)]


def old_words(policy, dt, n):
    """Old content of a destination: all ones, or (init_sensitive) dense positive values."""
    return vals("init_sensitive", dt, n) if policy == "init_sensitive" else p1.sentinels(dt, n)


# --------------------------------------------------------------------------
# mconv.ew / mfrint{m,n,p,z}.ew
# --------------------------------------------------------------------------
def elemwise(instr, pol, src, dst, op=None):
    nsq = max(src.pack_factor, dst.pack_factor)
    lay = p1.layout(src, dst, nsq)
    if lay is None:
        return
    s_base, d_base = lay
    elems = vals(pol, src, 16 * nsq)
    outs, flags, sat = [], 0, 0
    for e in elems:
        if op is None:
            o, f = Z.convert(e, src, dst)
            sat |= f & Z.SAT
        else:
            o, f = Z.frint(e, src, dst, op)
        outs.append(o)
        flags |= f & 0x1F
    c = case(instr, f"{pol}-{src.name}-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv" if op is None else "mfrint",
             pol, f"{src.name} -> {dst.name}")
    p1.put(c, s_base, src, elems, nsq)
    nregs = p1.put(c, d_base, dst, old_words(pol, dst, 16 * nsq), nsq)
    p1.want(c, d_base, dst, outs, nsq)
    p1.dst_regs(c, d_base, nregs)
    c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
    emit(c)


def fam_mconv():
    I, F = integer, fp
    tuples = [(F("fp16"), F("fp32")), (F("fp32"), F("fp16")), (F("fp64"), F("fp16")), (F("fp64"), F("fp32")),
              (F("bf16"), F("fp16")), (F("fp32"), I(32)), (I(32), F("fp32")), (I(16), I(32)),
              (I(32, True, True), I(8, True, True)), (I(32, False), F("fp16"))]
    for src, dst in tuples:
        for pol in POLICIES:
            elemwise("mconv.ew", pol, src, dst)
    # every rounding mode at its decision boundary: ties, and values one ulp either side of a tie
    ties = [0.5, 1.5, 2.5, -0.5, -1.5, -2.5, 3.5, -3.5, 1.4990234375, 0.5009765625, 2.4990234375, -2.5009765625,
            1.0, -1.0, 0.25, -0.75, 4.5, -4.5, 7.5, -7.5, 0.4990234375, -0.4990234375, 1.001953125, -1.001953125,
            1.4999999403953552, 2.4999999, 0.4999999701976776, -1.4999999403953552, 0.50000006, 1.5000001]
    for src in (F("fp32"), F("fp16")):
        for rnd in range(4):                       # float -> integer
            dst = I(32, True, False, rnd)
            nsq = max(src.pack_factor, dst.pack_factor)
            elems = [raw(v, src) for v in cyc(ties, 16 * nsq)]
            outs, flags, _ = p1.converted(elems, src, dst)
            s_base, d_base = p1.layout(src, dst, nsq)
            c = case("mconv.ew", f"ties-{src.name}-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv",
                     "relop_boundary_hit", f"ties at .5, {src.name} -> {dst.name}")
            p1.put(c, s_base, src, elems, nsq)
            nregs = p1.put(c, d_base, dst, p1.sentinels(dst, 16 * nsq), nsq)
            p1.want(c, d_base, dst, outs, nsq)
            p1.dst_regs(c, d_base, nregs)
            c.csrs(amestatus=0, amefflags=flags, amexsat=0)
            emit(c)
        for rnd in range(6):                       # float -> float
            dst = F("fp16", rnd) if src.name == "fp32" else F("e4m3", rnd)
            nsq = max(src.pack_factor, dst.pack_factor)
            pool = ties + [1.0625, 1.03125, 9.5, 15.5, 17.0, 240.0, 256.0, 512.0, 1.0009765625, 1.00048828125]
            elems = [raw(v, src) for v in cyc(pool, 16 * nsq)]
            outs, flags, _ = p1.converted(elems, src, dst)
            s_base, d_base = p1.layout(src, dst, nsq)
            c = case("mconv.ew", f"ties-{src.name}-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv",
                     "relop_boundary_hit", f"ties {src.name} -> {dst.name}")
            p1.put(c, s_base, src, elems, nsq)
            nregs = p1.put(c, d_base, dst, p1.sentinels(dst, 16 * nsq), nsq)
            p1.want(c, d_base, dst, outs, nsq)
            p1.dst_regs(c, d_base, nregs)
            c.csrs(amestatus=0, amefflags=flags, amexsat=0)
            emit(c)
    for rnd in range(6):                           # FP64 -> FP16 at ties (the BUG-002 neighbourhood)
        src, dst = F("fp64"), F("fp16", rnd)
        nsq = 2
        pool = ties + [1 + 2.0 ** -11, 1 + 3 * 2.0 ** -13, 65504.0, 65520.0, 2.0 ** -24, 3 * 2.0 ** -25, 2.0 ** -14,
                       1 + 2.0 ** -11 - 2.0 ** -51, 2 + 2.0 ** -10 - 2.0 ** -50, 0.5 + 2.0 ** -12 - 2.0 ** -52,
                       1 + 2.0 ** -11 + 2.0 ** -51, 1 + 2.0 ** -24 - 2.0 ** -51]
        elems = [raw(v, src) for v in cyc(pool, 16 * nsq)]
        outs, flags, _ = p1.converted(elems, src, dst)
        s_base, d_base = p1.layout(src, dst, nsq)
        c = case("mconv.ew", f"ties-fp64-to-{dst.name}", {"md": d_base, "ms1": s_base}, "A", "mconv",
                 "relop_boundary_hit", "ties fp64 -> fp16")
        p1.put(c, s_base, src, elems, nsq)
        nregs = p1.put(c, d_base, dst, p1.sentinels(dst, 16 * nsq), nsq)
        p1.want(c, d_base, dst, outs, nsq)
        p1.dst_regs(c, d_base, nregs)
        c.csrs(amestatus=0, amefflags=flags, amexsat=0)
        emit(c)


def fam_mfrint():
    tuples = [(fp("fp16"), fp("fp16")), (fp("fp32"), fp("fp32")), (fp("fp64"), fp("fp64")),
              (fp("bf16"), fp("fp32")), (fp("e4m3"), fp("e4m3"))]
    for op in "mnpz":
        for s, d in tuples:
            for pol in POLICIES:
                elemwise(f"mfrint{op}.ew", pol, s, d, op)


# --------------------------------------------------------------------------
# mpack.ew.x / munpack.ew.x
# --------------------------------------------------------------------------
SLOT_INDEX = [0, 1, 2, 3, 5, 7, 8, 9, 15, 16, 17, 31, 32, 100, (1 << 31), (1 << 32) - 1, 1 << 32,
              (1 << 32) + 1, (1 << 63) - 1, -(1 << 63), -1]


def slot_codes(f, dt, keep):
    """A distinct code for every (slot, element) of a packed register; slot ``keep`` gets plain 0..15."""
    mask = (1 << dt.bits) - 1
    return [((k * 0x0103 + j * 7 + 3) & mask) if k != keep else j for k in range(f) for j in range(16)]


def fam_mpack():
    I, F = integer, fp
    tuples = [(I(32), I(16)), (F("fp32"), F("fp16")), (F("fp64"), F("bf16")), (F("fp32"), F("e4m3")),
              (I(64), I(8)), (I(32, False), I(4, False)), (F("fp32"), F("e5m2")), (I(32, True, False, 2), I(8))]
    for src, dst in tuples:
        f = dst.pack_factor
        s = p1.src_base(src)
        for pol in POLICIES:
            elems = vals(pol, src, 16)
            outs, flags, sat = p1.converted(elems, src, dst)
            slot = f // 2 if pol != "boundary_last_element" else f - 1
            old = slot_codes(f, dst, slot)
            new = old[:]
            new[slot * 16:(slot + 1) * 16] = outs
            c = case("mpack.ew.x", f"{pol}-{src.name}-to-{dst.name}", {"md": 8, "rs1": 10, "ms2": s}, "A", "mpack",
                     pol, f"{src.name} -> {dst.name}, slot {slot} of {f}")
            c.registers = {"a0": slot}
            p1.put(c, s, src, elems)
            p1.put(c, 8, dst, old, f)
            p1.want(c, 8, dst, new, f)
            p1.dst_regs(c, 8, 1)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            emit(c)
    # 6.92: slot = low log2(pack_factor) bits of X[rs1]; higher bits ignored; other slots preserved
    for src, dst in ((I(32), I(8)), (F("fp32"), F("fp16")), (I(64, False), I(4, False)), (F("fp64"), F("e5m2"))):
        f = dst.pack_factor
        s = p1.src_base(src)
        elems = vals("dense_nonzero", src, 16)
        outs, flags, sat = p1.converted(elems, src, dst)
        for idx in SLOT_INDEX:
            slot = idx & (f - 1)
            old = slot_codes(f, dst, slot)
            new = old[:]
            new[slot * 16:(slot + 1) * 16] = outs
            c = case("mpack.ew.x", f"slot-{idx & ((1 << 64) - 1):x}-{dst.name}", {"md": 8, "rs1": 10, "ms2": s},
                     "A", "mpack", "relop_boundary_hit", f"X[rs1]={idx:#x} -> slot {slot} of {f}")
            c.registers = {"a0": idx}
            p1.put(c, s, src, elems)
            p1.put(c, 8, dst, old, f)
            p1.want(c, 8, dst, new, f)
            p1.dst_regs(c, 8, 1)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            emit(c)


def fam_munpack():
    I, F = integer, fp
    tuples = [(I(16), I(32)), (F("fp16"), F("fp32")), (F("bf16"), F("fp64")), (F("e4m3"), F("fp32")),
              (I(8), I(64)), (I(4, False), I(32, False)), (F("e5m2"), F("fp32")), (I(8), I(32, True, True, 3))]
    for src, dst in tuples:
        f = src.pack_factor
        for pol in POLICIES:
            elems = vals(pol, src, 16)
            outs, flags, sat = p1.converted(elems, src, dst)
            slot = f // 2 if pol != "boundary_last_element" else f - 1
            src_reg = slot_codes(f, src, -1)
            src_reg[slot * 16:(slot + 1) * 16] = elems
            c = case("munpack.ew.x", f"{pol}-{src.name}-to-{dst.name}", {"md": 8, "rs1": 10, "ms2": 1}, "A", "munpack",
                     pol, f"{src.name}, slot {slot} of {f} -> {dst.name}")
            c.registers = {"a0": slot}
            nregs = p1.put(c, 8, dst, old_words(pol, dst, 16))
            p1.put(c, 1, src, src_reg, f)
            p1.want(c, 8, dst, outs)
            p1.want(c, 1, src, src_reg, f)                       # the source must be preserved
            p1.dst_regs(c, 8, nregs)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            emit(c)
    # 6.138: slot = low log2(pack_factor) bits of X[rs1]
    for src, dst in ((I(8), I(32)), (F("fp16"), F("fp32")), (I(4, False), I(32, False)), (F("e5m2"), F("fp64"))):
        f = src.pack_factor
        elems = vals("dense_nonzero", src, 16)
        outs, flags, sat = p1.converted(elems, src, dst)
        for idx in SLOT_INDEX:
            slot = idx & (f - 1)
            src_reg = slot_codes(f, src, -1)
            src_reg[slot * 16:(slot + 1) * 16] = elems
            c = case("munpack.ew.x", f"slot-{idx & ((1 << 64) - 1):x}-{src.name}", {"md": 8, "rs1": 10, "ms2": 1},
                     "A", "munpack", "relop_boundary_hit", f"X[rs1]={idx:#x} -> slot {slot} of {f}")
            c.registers = {"a0": idx}
            nregs = p1.put(c, 8, dst, p1.sentinels(dst, 16))
            p1.put(c, 1, src, src_reg, f)
            p1.want(c, 8, dst, outs)
            p1.want(c, 1, src, src_reg, f)
            p1.dst_regs(c, 8, nregs)
            c.csrs(amestatus=0, amefflags=flags, amexsat=1 if sat else 0)
            emit(c)


# --------------------------------------------------------------------------
# mmov.m.m / mmov.m.a / mmov.a.m
# --------------------------------------------------------------------------
def mmov_one(instr, pol, dt, desc, fields, src_reg, dst_reg, acc_index=0, load=None, readback=None, old=None):
    """One move case: squares come from M ``src_reg`` and are expected at M ``dst_reg``.
    ``load`` / ``readback`` are helper moves needed when the accumulator is involved."""
    f = dt.pack_factor
    elems = p1.pattern(dt, 16 * f) if pol is None else vals(pol, dt, 16 * f)
    c = case(instr, desc[0], fields, "A", instr, pol or "relop_boundary_hit", desc[1])
    if instr != "mmov.m.m":
        c.type(f"acc{acc_index}", dt)
    p1.put(c, src_reg, dt, elems, f)
    nregs = p1.put(c, dst_reg, dt, old if old is not None else old_words(pol or "", dt, 16 * f), f)
    if load:
        c.helper("before", "mmov.a.m", acc=acc_index, ms=src_reg)
    if readback:
        c.helper("after", "mmov.m.a", md=dst_reg, acc=acc_index)
    p1.want(c, dst_reg, dt, elems, f)
    p1.dst_regs(c, dst_reg, nregs)
    c.csrs(amestatus=0)
    return emit(c)


def fam_mmov():
    dts = [fp("fp16"), integer(8), fp("e4m3"), fp("fp32"), integer(32), fp("fp64"), integer(64), integer(128),
           fp("bf16"), integer(4, False)]
    acc_dts = [dt for dt in dts if dt.pack_factor <= 4]            # Int4/Uint4 cannot be an accumulator type (P-3)
    for dt in dts:
        s = p1.src_base(dt)
        for pol in LAYOUT_POLICIES:
            mmov_one("mmov.m.m", pol, dt, (f"{pol}-{dt.name}", f"mmov.m.m {dt.name} -> {dt.name}"),
                     {"md": 8, "ms": s}, s, 8)
            if dt in acc_dts:
                mmov_one("mmov.a.m", pol, dt, (f"{pol}-{dt.name}", f"mmov.a.m M {dt.name} -> acc0"),
                         {"acc": 0, "ms": s}, s, 8, readback=True)
                mmov_one("mmov.m.a", pol, dt, (f"{pol}-{dt.name}", f"mmov.m.a acc0 -> M {dt.name}"),
                         {"md": 8, "acc": 0}, s, 8, load=True)
    # ---- register-group and accumulator boundaries (2.3.2, 6.1.1 rules 3-4, 6.59, 6.60) ----
    for dt in dts:
        f, g = dt.pack_factor, dt.group
        s = p1.src_base(dt)
        last = 32 - f * g                                      # the operand group ends at M31
        mmov_one("mmov.m.m", "relop_boundary_hit", dt, (f"last-register-{dt.name}", "mmov.m.m: group ends at M31"),
                 {"md": last, "ms": s}, s, last)
        if dt in acc_dts:
            mmov_one("mmov.m.a", "relop_boundary_hit", dt, (f"last-register-{dt.name}", "mmov.m.a: group ends at M31"),
                     {"md": last, "acc": 0}, s, last, load=True)
            mmov_one("mmov.a.m", "relop_boundary_hit", dt, (f"last-register-{dt.name}", "mmov.a.m: source group ends at M31"),
                     {"acc": 0, "ms": last}, last, 8, readback=True)
            if f == 1:                                         # only a non-packed accumulator holds exactly one square
                mmov_one("mmov.m.a", "relop_boundary_hit", dt, (f"last-accumulator-{dt.name}", "mmov.m.a acc3 -> M"),
                         {"md": 8, "acc": 3}, s, 8, acc_index=3, load=True)
                mmov_one("mmov.a.m", "relop_boundary_hit", dt, (f"last-accumulator-{dt.name}", "mmov.a.m M -> acc3"),
                         {"acc": 3, "ms": s}, s, 8, acc_index=3, readback=True)
            if f > 1:
                # 6.59 / 6.60: every derived accumulator index is checked before any transfer
                exact, over = 4 - f, 5 - f
                mmov_one("mmov.m.a", "relop_boundary_hit", dt, (f"acc-exact-fit-{dt.name}", f"accumulators {exact}..3 (exact fit)"),
                         {"md": 8, "acc": exact}, s, 8, acc_index=exact, load=True)
                mmov_one("mmov.a.m", "relop_boundary_hit", dt, (f"acc-exact-fit-{dt.name}", f"accumulators {exact}..3 (exact fit)"),
                         {"acc": exact, "ms": s}, s, 8, acc_index=exact, readback=True)
                for instr, fields in (("mmov.m.a", {"md": 8, "acc": over}), ("mmov.a.m", {"acc": over, "ms": s})):
                    c = case(instr, f"acc-span-trap-{dt.name}", fields, "T", instr, "relop_boundary_hit",
                             f"{instr}: accumulator span {over}..4 exceeds AME_NUM_ACC_REGS: Illegal Instruction")
                    c.type(f"acc{over}", dt)
                    p1.put(c, s, dt, p1.pattern(dt, 16 * f), f)
                    if instr == "mmov.m.a":                          # md needs its datatype: the trap must come from the span
                        p1.put(c, 8, dt, p1.sentinels(dt, 16 * f), f)
                    c.trap = 2
                    emit(c)
        if g > 1:
            # A misaligned base cannot carry a descriptor (msettyp raises Illegal Instruction, 2.3.1), so the
            # alignment check of rule 4 is unreachable.  What is reachable is rule 3: a group whose base has no
            # descriptor is an unsupported tuple -> amestatus.UN, no trap, no write, accumulator untouched.
            q = p1.pattern(dt, 16 * f)
            for instr, where in (("mmov.m.m", "md"), ("mmov.m.m", "ms"), ("mmov.m.a", "md"), ("mmov.a.m", "ms")):
                fields = {"mmov.m.m": {"md": 8, "ms": 8}, "mmov.m.a": {"md": 8, "acc": 0}, "mmov.a.m": {"acc": 0, "ms": 8}}[instr]
                fields[where] = 1                                  # M1: no descriptor, not a multiple of g
                c = case(instr, f"nodesc-{where}-{dt.name}", fields, "U", instr, "relop_boundary_hit",
                         f"{instr}: {where}=1 has no descriptor (misaligned for a {g}-register group): UN only")
                if instr != "mmov.m.m":
                    c.type("acc0", dt)
                p1.put(c, 8, dt, q, f)                              # the well-formed operand at M8
                if instr != "mmov.m.m":
                    c.helper("before", "mmov.a.m", acc=0, ms=8)      # acc0 <- Q
                if instr == "mmov.a.m":
                    c.helper("after", "mmov.m.a", md=12, acc=0)      # acc0 must still hold Q
                    p1.put(c, 12, dt, p1.sentinels(dt, 16 * f), f)
                    p1.want(c, 12, dt, q, f)
                    p1.dst_regs(c, 12, g)
                for r_ in range(g):                                # the group at M1: initialised but left without descriptor
                    c.tile(1 + r_, [p1.SENT] * 16)
                p1.want(c, 1, dt, p1.sentinels(dt, 16 * f), f)       # the group at M1 is not written
                p1.dst_regs(c, 1, g)
                if instr == "mmov.m.m" and where == "ms":
                    p1.want(c, 8, dt, q, f)                          # md is left unchanged
                    p1.dst_regs(c, 8, g)
                c.csrs(amestatus=1, amefflags=0, amexsat=0)
                emit(c)
    # ---- overlap (6.1.2): operands are read from the state before the instruction ----
    # Register groups are multiples of their size and packed squares share one register, so two
    # groups of the same datatype either coincide or are disjoint: only complete overlap exists.
    for dt in dts:
        f, g = dt.pack_factor, dt.group
        span = f * g
        elems = p1.pattern(dt, 16 * f)
        c = case("mmov.m.m", f"self-{dt.name}", {"md": 8, "ms": 8}, "A", "mmov.m.m", "init_sensitive",
                 f"mmov.m.m md == ms ({dt.name})")
        p1.put(c, 8, dt, elems, f)
        p1.want(c, 8, dt, elems, f)
        p1.dst_regs(c, 8, span)
        c.csrs(amestatus=0)
        emit(c)


# --------------------------------------------------------------------------
# mcolbcast.ew.x / mrowbcast.ew.x
# --------------------------------------------------------------------------
BCAST_INDEX = [0, 1, 2, 3, 4, 5, 8, 15, 16, 31, 32, 1 << 31, (1 << 32) - 1, 1 << 32, (1 << 32) + 1, (1 << 32) + 2,
               (1 << 32) + 3, (1 << 32) + 4, (1 << 32) + 5, (1 << 63) - 1, (1 << 63) + 1, -(1 << 63),
               -(1 << 32), -(1 << 32) - 1, -1]


def fam_bcast():
    for instr, axis in (("mcolbcast.ew.x", "col"), ("mrowbcast.ew.x", "row")):
        for dt in (fp("fp32"), integer(32), fp("fp64"), integer(64), integer(128), fp("fp32", 1)):
            s = p1.src_base(dt)
            elems = vals("dense_nonzero", dt, 16)
            for pol, idx in (("relop_boundary_hit", 1), ("boundary_last_element", 3), ("head_heavy", 0), ("tail_heavy", 2)):
                out = [elems[Z.square_index(i, idx) if axis == "col" else Z.square_index(idx, j)]
                       for i in range(N) for j in range(N)]
                c = case(instr, f"{pol}-{dt.name}", {"md": 8, "rs1": 10, "ms2": s}, "A", "bcast", pol,
                         f"{instr} index {idx} {dt.name}")
                c.registers = {"a0": idx}
                p1.put(c, s, dt, elems)
                nregs = p1.put(c, 8, dt, old_words("init_sensitive" if pol == "head_heavy" else "", dt, 16))
                p1.want(c, 8, dt, out)
                p1.dst_regs(c, 8, nregs)
                c.csrs(amestatus=0)
                emit(c)
        dt, s = integer(32), p1.src_base(integer(32))
        elems = vals("dense_nonzero", dt, 16)
        for idx in BCAST_INDEX:                   # 6.24: low 32 bits are an unsigned index; >= N is Illegal Instruction
            index = idx & 0xFFFFFFFF
            out = None
            if index < N:
                out = [elems[Z.square_index(i, index) if axis == "col" else Z.square_index(index, j)]
                       for i in range(N) for j in range(N)]
            c = case(instr, f"index-{idx & ((1 << 64) - 1):x}", {"md": 8, "rs1": 10, "ms2": s}, "A" if out else "T",
                     "bcast", "relop_boundary_hit", f"{instr}: X[rs1]={idx:#x} -> index {index}")
            c.registers = {"a0": idx}
            p1.put(c, s, dt, elems)
            if out:
                p1.put(c, 8, dt, p1.sentinels(dt, 16))
                p1.want(c, 8, dt, out)
                p1.dst_regs(c, 8, 1)
                c.csrs(amestatus=0)
            else:
                p1.put(c, 8, dt, p1.sentinels(dt, 16))              # md still needs its datatype: the trap must win
                c.trap = 2
                c.note = "6.24: an index outside [0, sqrt(AME_NELEM)) raises Illegal Instruction"
            emit(c)


# --------------------------------------------------------------------------
# mmove{8,16,32,64}.m.x / mmove{8,16,32,64}.x.m   (6.62 - 6.69)
# --------------------------------------------------------------------------
POSITIONS = [0, 1, 7, 8, 9, 15, 16, 31, 32, 33, 63, 64, 65, 127, 128, 129, 255, 256, 257, 511, 512, 513,
             1023, 1024, (1 << 32) - 1, 1 << 32, (1 << 32) + 1, 1 << 63, (1 << 63) + 1, -(1 << 63), -(1 << 32) - 1, -1]
VALUES = {"zero": lambda w: 0, "one": lambda w: 1, "max": lambda w: (1 << w) - 1, "msb": lambda w: 1 << (w - 1),
          "max-1": lambda w: (1 << w) - 2, "88": lambda w: 88, "aa": lambda w: int("AA" * (w // 8), 16),
          "55": lambda w: int("55" * (w // 8), 16)}


def mmove_pos(x, w):
    return x % (512 // w)                       # low log2(N * row_elements) bits of X[rs1] (6.62)


def mmove_policy(x, w):
    count, row, p = 512 // w, 128 // w, x % (512 // w)
    if x >= count or x < 0:                     # only the low bits are used
        return "extreme_magnitude"
    if p in (count - 1, count - 2):
        return "boundary_last_element"
    if p in (row - 1, row, row + 1):
        return "structured_ramp"                # row boundary
    if p in (0, 1):
        return "head_heavy"
    return "relop_boundary_hit"


def mmove_image(words):
    return b"".join((int(w) & 0xFFFFFFFF).to_bytes(4, "little") for w in words)


def mmove_words(img):
    return [int.from_bytes(img[4 * k:4 * k + 4], "little") for k in range(16)]


def mmove_to(words, w, pos, value):             # mmove{w}.m.x: low w bits of X[rs2] into element ``pos``
    img = bytearray(mmove_image(words))
    start = pos * w // 8
    img[start:start + w // 8] = (value & ((1 << w) - 1)).to_bytes(w // 8, "little")
    return mmove_words(bytes(img))


def mmove_from(words, w, pos):                  # mmove{w}.x.m: zero-extended element ``pos``
    img = mmove_image(words)
    start = pos * w // 8
    return int.from_bytes(img[start:start + w // 8], "little")


def fam_mmove():
    dense = [int.from_bytes(bytes(range(4 * k, 4 * k + 4)), "little") for k in range(16)]      # bytes 0..63
    patterns = {"dense_nonzero": dense, "large_magnitude": [0xFFFFFFFF] * 16, "near_zero": [0] * 16,
                "alternating_sign": [0xFF00FF00, 0x00FF00FF] * 8, "boundary_last_element": [0] * 15 + [0xFF000000],
                "head_heavy": [0xFFFFFFFF] * 4 + [0] * 12, "tail_heavy": [0] * 12 + [0xFFFFFFFF] * 4,
                "sparse_extreme": [0, 0, 0x000000FF] + [0] * 13}
    for w in (8, 16, 32, 64):
        for x in POSITIONS:
            pos, pol = mmove_pos(x, w), mmove_policy(x, w)
            for name, make in VALUES.items():
                value = make(w)
                c = case(f"mmove{w}.m.x", f"{pol}-pos{x}-value-{name}", {"md": 0, "rs2": 11, "rs1": 10}, "A", "mmove",
                         pol, f"mmove{w}.m.x X[rs1]={x} -> position {pos}, value {name}")
                c.variant = f"value={name}"
                c.registers = {"a0": x, "a1": value}
                c.tile(0, dense)
                c.want(0, mmove_to(dense, w, pos, value))
                p1.dst_regs(c, 0, 1)
                c.csrs(amestatus=0)
                emit(c)
            for pol, words in patterns.items():
                c = case(f"mmove{w}.x.m", f"{pol}-pos{x}", {"rd": 11, "ms2": 0, "rs1": 10}, "A", "mmove", pol,
                         f"mmove{w}.x.m X[rs1]={x} -> position {pos} of a {pol} register")
                c.variant = f"X[rs1]={x}"
                c.registers = {"a0": x, "a1": "0x7fffffffffffffff"}
                c.tile(0, words)
                c.expect["a1"] = mmove_from(words, w, pos)
                c.expect["amestatus"] = 0
                p1.dst_regs(c, 0, 1)
                emit(c)


FAMILIES = {"mconv": fam_mconv, "mfrint": fam_mfrint, "mpack": fam_mpack, "munpack": fam_munpack, "mmov": fam_mmov,
            "bcast": fam_bcast, "mmove": fam_mmove}


def main():
    wanted = sys.argv[1:] or list(FAMILIES)
    for name in wanted:
        before = len(p1.MANIFEST)
        FAMILIES[name]()
        print(f"{name:10} {len(p1.MANIFEST) - before:5} cases")
    with (p1.OUT / "manifest.jsonl").open("w", encoding="utf-8") as stream:
        for m in p1.MANIFEST:
            stream.write(json.dumps(m, ensure_ascii=False) + "\n")
    counts = {}
    for m in p1.MANIFEST:
        key = (m["id"].split("/")[0], m["class"])
        counts[key] = counts.get(key, 0) + 1
    print("total", len(p1.MANIFEST))
    print("  " + "  ".join(f"{i}:{k}={v}" for (i, k), v in sorted(counts.items())))


if __name__ == "__main__":
    main()
