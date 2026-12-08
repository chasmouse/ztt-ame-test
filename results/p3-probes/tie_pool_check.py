#!/usr/bin/env python3
"""One-off check before generating cases/p3-extra: emulate the simulator's long-double conversion
(zttRoundFloat + zttRoundIncrement) with exact rationals and confirm, for the Int128 -> FP tie pool,
(a) the unmutated emulation agrees with the golden model (so the cases pass on the unmutated build),
(b) which of the rounding-decision mutants (119, 121-125) each rounding mode distinguishes."""
import sys
from fractions import Fraction as Fr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # results/p3-probes/<this file> -> repository root
sys.path.insert(0, str(ROOT / "model"))
import ztt as Z  # noqa: E402

MODES = ["rne", "rtz", "rdn", "rup", "rmm", "rno"]


def normal(d, integral, neg, mode):
    return {"rne": d > Fr(1, 2) or (d == Fr(1, 2) and integral & 1), "rtz": False, "rdn": neg and d != 0,
            "rup": (not neg) and d != 0, "rmm": d >= Fr(1, 2), "rno": d != 0 and not (integral & 1)}[mode]


MUT = {119: ("rmm", lambda d, i, n: d >= Fr(1, 2) - Fr(1, 2 ** 40)), 121: ("rne", lambda d, i, n: d >= Fr(1, 2)),
       124: ("rmm", lambda d, i, n: d > Fr(1, 2) or (d == Fr(1, 2) and i & 1)),
       122: ("rdn", lambda d, i, n: (not n) and d != 0), 123: ("rtz", lambda d, i, n: d >= Fr(1, 2)),
       125: ("rno", lambda d, i, n: d != 0)}


def emu(v, dt, mode, mid=None):
    """Significand (as an integer with the hidden bit) that zttRoundFloat produces for an exactly
    represented long double ``v``; None when the value overflows or is subnormal (not in the pool)."""
    neg = v < 0
    m = Fr(abs(v))
    e = m.numerator.bit_length() - m.denominator.bit_length()
    if Fr(2) ** e > m:
        e -= 1
    if e + dt.bias > 2 ** dt.expw - 2 or e + dt.bias <= 0:
        return None
    scaled = (m / Fr(2) ** (e + 1) * 2 - 1) * 2 ** dt.frac
    integral = scaled.numerator // scaled.denominator
    d = scaled - integral
    inc = normal(d, integral, neg, mode) if mid is None else MUT[mid][1](d, integral, neg)
    return (1 << dt.frac) | (integral + inc)


def expected_significand(raw, dt):
    neg, mant, _ = Z.fp_exact(raw, dt)
    return mant


def main():
    src = (ROOT / "gen/p3_extra.py").read_text()
    ns: dict = {}
    exec(src[src.index("TIE32 ="):src.index("def fam_wide_to_fp")], ns)      # defines WIDE / EPS64
    WIDE, EPS64 = ns["WIDE"], ns["EPS64"]
    i128 = Z.integer(128)
    pool = WIDE + [-v for v in WIDE if v]
    for base in ("fp32", "fp64", "fp16"):
        for rnd in range(6):
            dt = Z.fp(base, rnd)
            agree = kills = 0
            diff = set()
            for v in pool:
                exp = expected_significand(Z.convert(v & ((1 << 128) - 1), i128, dt)[0], dt)
                got = emu(v, dt, MODES[rnd])
                agree += got == exp
                for mid, (mode, _) in MUT.items():
                    if mode == MODES[rnd] and emu(v, dt, mode, mid) != got:
                        diff.add(mid)
            print(f"{base} {MODES[rnd]}: emulation == model for {agree}/{len(pool)} values; mutants told apart: {sorted(diff)}")
    # the value that is 2**-40 ulp below a tie, for the record
    v = EPS64
    scaled = (Fr(v) / Fr(2) ** 64 * 2 - 1) * 2 ** 23
    print("EPS64: discarded =", scaled - (scaled.numerator // scaled.denominator), " 2^-40 =", Fr(1, 2 ** 40))


if __name__ == "__main__":
    main()
