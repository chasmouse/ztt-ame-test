"""Self-check of the golden model before it is used as an oracle.

CPython's own float conversions (``struct``) act as an independent reference
for decoding and round-to-nearest-even (exhaustively for FP16, sampled for
FP32/FP64); hand-derived vectors cover the other rounding modes, subnormals,
overflow, float<->int, mfrint and layout.

    python3 -m unittest model.test_ztt -v
"""
import random
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ztt  # noqa: E402
from ztt import (NX, NV, OF, SAT, UF, canonical_nan, convert, decode_descriptor,
                 elements_to_words, fp, fp_classify, fp_exact, fp_to_fp, frint,
                 int_round, integer, max_finite, round_to_fp,
                 words_to_elements)

F16, BF16, F32, F64 = fp("fp16"), fp("bf16"), fp("fp32"), fp("fp64")
E4M3, E5M2 = fp("e4m3"), fp("e5m2")
I8, U8, I16, U16, I32, U32, I64 = (integer(8), integer(8, False), integer(16),
                                   integer(16, False), integer(32), integer(32, False),
                                   integer(64))


def f32(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def f64(x: float) -> int:
    return struct.unpack("<Q", struct.pack("<d", x))[0]


def h16(raw: int) -> float:
    return struct.unpack("<e", struct.pack("<H", raw))[0]


def w32(raw: int) -> float:
    return struct.unpack("<f", struct.pack("<I", raw))[0]


def w64(raw: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", raw))[0]


class DescriptorTests(unittest.TestCase):
    def test_known_encodings(self):
        self.assertEqual(F16.descriptor(), 0x14300110)
        self.assertEqual(BF16.descriptor(), 0x20300110)
        self.assertEqual(F32.descriptor(), 0x20300120)
        self.assertEqual(F64.descriptor(), 0x2C300140)
        self.assertEqual(I32.descriptor(), 0x40000020)
        self.assertEqual(U32.descriptor(), 0x20)
        self.assertEqual(I16.descriptor(), 0x40000010)
        self.assertEqual(fp("fp16", 1).descriptor(), 0x14700110)                   # RTZ
        self.assertEqual(integer(32, True, True, 1).descriptor(), 0x68000020)      # i32 RNE saturating
        self.assertEqual(E4M3.descriptor(), 0x10100108)
        self.assertEqual(E5M2.descriptor(), 0x14300108)

    def test_roundtrip_all_standard_types(self):
        dts = [integer(b, s, sat, r) for b in (4, 8, 16, 32, 64, 128)
               for s in (False, True) for sat in (False, True) for r in range(4)]
        dts += [fp(n, r) for n in ("fp16", "bf16", "fp32", "fp64", "e4m3", "e5m2")
                for r in range(6)]
        for dt in dts:
            self.assertEqual(decode_descriptor(dt.descriptor()), dt, dt.name)
            self.assertEqual(ztt.dtype_of(dt.descriptor()), dt)
            self.assertEqual(ztt.dtype_of(dt.name), dt)

    def test_unsupported_encodings(self):
        base = F16.descriptor()
        bad = [0,                                      # uninitialized
               1 << 31,                                # custom
               0x40000220,                             # integer reserved bit 9
               (base & ~0x03C00000) | (6 << 22),       # rounding 6 reserved
               (base & ~(1 << 20)),                    # denorm = 0
               (base & ~0x7C000000) | (4 << 26),       # exp width 4 with 16 bits: unknown
               base | 0x200,                           # fp reserved bit 9
               0x1FFFFFFFF,                            # above 32 bits
               0x12000104]                             # size 4 with exp width 4: unknown
        for v in bad:
            self.assertIsNone(decode_descriptor(v), hex(v))
        self.assertIsNotNone(decode_descriptor(0x60000020))     # sign + sat + RNU is valid
        self.assertEqual(decode_descriptor(0x15700110), fp("fp16", 5))   # RNO is valid

    def test_geometry(self):
        self.assertEqual((F16.pack_factor, F16.group, F16.reg_elements), (2, 1, 32))
        self.assertEqual((F32.pack_factor, F32.group, F32.reg_elements), (1, 1, 16))
        self.assertEqual((F64.pack_factor, F64.group, F64.reg_elements), (1, 2, 8))   # 8 per register, 16 per square
        self.assertEqual((I8.pack_factor, I8.group, I8.reg_elements), (4, 1, 64))
        self.assertEqual(ztt.span_registers(F16, 2), 1)
        self.assertEqual(ztt.span_registers(F32, 2), 2)
        self.assertEqual(ztt.span_registers(F64, 2), 4)


class ExhaustiveAgainstStruct(unittest.TestCase):
    def test_all_fp16_patterns_decode_and_encode(self):
        for raw in range(1 << 16):
            if fp_classify(raw, F16) in ("nan", "inf"):       # fp_exact is for finite values
                continue
            neg, mant, exp2 = fp_exact(raw, F16)
            self.assertEqual(round_to_fp(neg, mant, exp2, F32)[0], f32(h16(raw)), hex(raw))
            wide = fp_to_fp(raw, F16, F32)[0]            # exact widening ...
            self.assertEqual(fp_to_fp(wide, F32, F16)[0], raw, hex(raw))  # ... and narrowing is the identity

    def test_f32_f64_rounding_matches_struct(self):
        rng = random.Random(20261203)
        for _ in range(200000):
            raw = rng.getrandbits(32)
            if fp_classify(raw, F32) != "nan":
                self.assertEqual(fp_to_fp(raw, F32, F64)[0],
                                 struct.unpack("<Q", struct.pack("<d", w32(raw)))[0])
            d = rng.getrandbits(64)
            if fp_classify(d, F64) != "nan":
                v = w64(d)
                if abs(v) < 3e38:                           # struct refuses to overflow
                    self.assertEqual(fp_to_fp(d, F64, F32)[0], f32(v))
                if abs(v) < 65500:
                    self.assertEqual(fp_to_fp(d, F64, F16)[0],
                                     struct.unpack("<H", struct.pack("<e", v))[0])

    def test_f32_to_f16_rne_matches_struct(self):
        rng = random.Random(7531)
        for _ in range(100000):
            raw = rng.getrandbits(32)
            v = w32(raw)
            if fp_classify(raw, F32) == "nan" or abs(v) >= 65504:
                continue
            self.assertEqual(fp_to_fp(raw, F32, F16)[0], struct.unpack("<H", struct.pack("<e", v))[0], hex(raw))

    def test_bf16_against_classic_truncate_and_rne(self):
        rng = random.Random(4242)
        for _ in range(100000):
            raw = rng.getrandbits(32)
            if fp_classify(raw, F32) == "nan":
                continue
            self.assertEqual(fp_to_fp(raw, F32, fp("bf16", 1))[0], raw >> 16)       # RTZ truncates
            rounded = (raw + 0x7FFF + ((raw >> 16) & 1)) >> 16                        # classic RNE
            self.assertEqual(fp_to_fp(raw, F32, BF16)[0], rounded, hex(raw))


class HandVectors(unittest.TestCase):
    def test_rounding_modes_f32_to_f16(self):
        # values that fall between adjacent fp16 numbers (1.5 and 2.5 are exact in fp16!)
        tie_even = f32(1 + 2.0 ** -11)              # midway 1.0 (even) / 1+2^-10
        near_up = f32(1 + 3 * 2.0 ** -11)           # midway 1+2^-10 (odd) / 1+2^-9 (even)
        tie_even_neg = f32(-(1 + 2.0 ** -11))
        #              RNE      RTZ      RDN      RUP      RMM      RNO
        exp_a = (0x3C00, 0x3C00, 0x3C00, 0x3C01, 0x3C01, 0x3C01)
        exp_b = (0x3C02, 0x3C01, 0x3C01, 0x3C02, 0x3C02, 0x3C01)   # RNO: truncated 0x3C01 is already odd
        exp_c = (0xBC00, 0xBC00, 0xBC01, 0xBC00, 0xBC01, 0xBC01)
        for rnd in range(6):
            dst = fp("fp16", rnd)
            self.assertEqual(fp_to_fp(tie_even, F32, dst), (exp_a[rnd], NX), rnd)
            self.assertEqual(fp_to_fp(near_up, F32, dst), (exp_b[rnd], NX), rnd)
            self.assertEqual(fp_to_fp(tie_even_neg, F32, dst), (exp_c[rnd], NX), rnd)

    def test_subnormals_and_underflow(self):
        self.assertEqual(fp_to_fp(f32(2.0 ** -24), F32, F16), (0x0001, 0))            # exact min subnormal
        self.assertEqual(fp_to_fp(f32(2.0 ** -25), F32, F16), (0x0000, NX | UF))      # tie -> even 0
        self.assertEqual(fp_to_fp(f32(3 * 2.0 ** -25), F32, F16), (0x0002, NX | UF))  # tie -> even
        self.assertEqual(fp_to_fp(f32(2.0 ** -25), F32, fp("fp16", 3)), (0x0001, NX | UF))   # RUP
        self.assertEqual(fp_to_fp(f32(-2.0 ** -25), F32, fp("fp16", 2)), (0x8001, NX | UF))  # RDN
        self.assertEqual(fp_to_fp(f32(2.0 ** -25), F32, fp("fp16", 5)), (0x0001, NX | UF))  # RNO jams LSB
        self.assertEqual(fp_to_fp(f32(2.0 ** -14 - 2.0 ** -24), F32, F16), (0x03FF, 0))    # max subnormal
        self.assertEqual(fp_to_fp(f32(2.0 ** -14), F32, F16), (0x0400, 0))                # min normal

    def test_overflow(self):
        # IEEE 754: overflow iff the rounded result (unbounded exponent range) exceeds emax
        self.assertEqual(fp_to_fp(f32(65519.0), F32, F16), (0x7BFF, NX))             # rounds to max finite
        self.assertEqual(fp_to_fp(f32(65520.0), F32, F16), (0x7C00, NX | OF))        # RNE -> 2^16 -> inf
        self.assertEqual(fp_to_fp(f32(65520.0), F32, fp("fp16", 1)), (0x7BFF, NX))    # RTZ -> max, no OF
        self.assertEqual(fp_to_fp(f32(65536.0), F32, fp("fp16", 1)), (0x7BFF, NX | OF))  # RTZ overflow
        self.assertEqual(fp_to_fp(f32(-65520.0), F32, fp("fp16", 3)), (0xFBFF, NX))   # RUP -> toward 0
        self.assertEqual(fp_to_fp(f32(-65536.0), F32, fp("fp16", 3)), (0xFBFF, NX | OF))
        self.assertEqual(fp_to_fp(f32(1e30), F32, BF16), (0x714A, NX))              # bf16 has the f32 exponent range
        self.assertEqual(fp_to_fp(0x7F7FFFFF, F32, BF16), (0x7F80, NX | OF))        # f32 max -> above midpoint -> inf
        self.assertEqual(fp_to_fp(f32(1e30), F32, E4M3), (0x7E, NX | OF))            # no inf: saturates
        self.assertEqual(fp_to_fp(f32(1e30), F32, fp("e4m3", 1)), (0x7E, NX | OF))
        self.assertEqual(fp_to_fp(0x7F800000, F32, E4M3), (0x7E, NX | OF))          # inf -> no inf: saturates, OF + NX (6.2.3)
        self.assertEqual(fp_to_fp(0xFF800000, F32, E4M3), (0xFE, NX | OF))
        self.assertEqual(fp_to_fp(0x7F800000, F32, E5M2), (0x7C, 0))                # e5m2 has infinities: exact
        self.assertEqual(frint(0x7F800000, F32, E4M3, "m"), (0x7E, NX | OF))        # mfrint keeps infinity -> saturates

    def test_e4m3_e5m2(self):
        self.assertEqual(max_finite(E4M3), 0x7E)                                     # 448
        self.assertEqual(fp_to_fp(f32(448.0), F32, E4M3), (0x7E, 0))
        self.assertEqual(fp_to_fp(f32(449.0), F32, E4M3), (0x7E, NX))                # below the midpoint
        self.assertEqual(fp_to_fp(f32(464.0), F32, E4M3), (0x7E, NX))                # tie -> even 448
        self.assertEqual(fp_to_fp(f32(465.0), F32, E4M3), (0x7E, NX | OF))           # rounds above max
        self.assertEqual(fp_to_fp(f32(465.0), F32, fp("e4m3", 1)), (0x7E, NX))       # RTZ: no overflow
        self.assertEqual(fp_to_fp(f32(2.0 ** -9), F32, E4M3), (0x01, 0))
        self.assertEqual(fp_to_fp(f32(2.0 ** -10), F32, E4M3), (0x00, NX | UF))
        self.assertEqual(fp_to_fp(f32(2.0 ** -10), F32, fp("e4m3", 3)), (0x01, NX | UF))
        self.assertEqual(canonical_nan(E4M3), 0x7F)
        self.assertEqual(max_finite(E5M2), 0x7B)                                     # 57344 = 1.75 x 2^15 (odd)
        self.assertEqual(fp_to_fp(f32(57344.0), F32, E5M2), (0x7B, 0))
        self.assertEqual(fp_to_fp(f32(61439.0), F32, E5M2), (0x7B, NX))
        self.assertEqual(fp_to_fp(f32(61440.0), F32, E5M2), (0x7C, NX | OF))         # tie -> even 2^16 -> inf
        self.assertEqual(canonical_nan(E5M2), 0x7E)                                  # exp all ones, quiet bit
        for raw in (0x7D, 0x7E, 0x7F):
            self.assertEqual(fp_classify(raw, E5M2), "nan")
        self.assertEqual(fp_classify(0x7C, E5M2), "inf")

    def test_nan_propagation(self):
        self.assertEqual(fp_to_fp(0x7F800001, F32, F16), (0x7E00, NV))     # sNaN -> canonical + NV
        self.assertEqual(fp_to_fp(0x7FC00123, F32, F16), (0x7E00, 0))      # qNaN -> canonical, no NV
        self.assertEqual(fp_to_fp(0xFFC00000, F32, F16), (0x7E00, 0))      # sign dropped (assumption A1)
        self.assertEqual(fp_to_fp(0x7C01, F16, F32), (0x7FC00000, NV))     # signalling fp16 NaN
        self.assertEqual(fp_to_fp(0x7E00, F16, F32), (0x7FC00000, 0))
        self.assertEqual(fp_to_fp(0x7BFF, F16, F32), (f32(65504.0), 0))    # max finite widens exactly

    def test_infinity_and_zero_signs(self):
        self.assertEqual(fp_to_fp(0x7F800000, F32, F16), (0x7C00, 0))
        self.assertEqual(fp_to_fp(0xFF800000, F32, BF16), (0xFF80, 0))
        self.assertEqual(fp_to_fp(0x80000000, F32, F16), (0x8000, 0))
        self.assertEqual(fp_to_fp(0x00000000, F32, BF16), (0x0000, 0))
        self.assertEqual(fp_to_fp(f32(2.0 ** -149), F32, F64)[0], f64(2.0 ** -149))  # f32 subnormal exact in f64

    def test_fp_to_int_rounding(self):
        for r, a, b in ((0, 3, -2), (1, 2, -2), (2, 2, -3), (3, 3, -3)):
            dst = integer(32, True, False, r)
            self.assertEqual(convert(f32(2.5), F32, dst), (a & 0xFFFFFFFF, NX), r)
            self.assertEqual(convert(f32(-2.5), F32, dst), (b & 0xFFFFFFFF, NX), r)
        self.assertEqual(convert(f32(7.0), F32, I32), (7, 0))                          # exact: no flags
        self.assertEqual(convert(f32(2147483520.0), F32, I32), (0x7FFFFF80, 0))        # largest f32 < 2^31
        self.assertEqual(convert(f32(2147483647.5), F32, I32), (0x80000000, NV))       # f32 value is 2^31: NV, wraps
        self.assertEqual(convert(f32(2147483647.5), F32, integer(32, True, True)), (0x7FFFFFFF, NV | SAT))
        self.assertEqual(convert(f32(-200.5), F32, I8), (0x38, NX | NV))               # ties up to -200: out of range
        self.assertEqual(convert(f32(-200.5), F32, integer(8, True, True)), (0x80, NX | NV | SAT))
        self.assertEqual(convert(f32(3.9999), F32, I32), (4, NX))
        self.assertEqual(convert(f32(3.9999), F32, integer(32, True, False, 2)), (3, NX))
        self.assertEqual(convert(f32(-1.25), F32, integer(32, True, False, 3)), (-1 & 0xFFFFFFFF, NX))  # ROD: odd toward +inf

    def test_fp_to_int_nan_inf_pinned(self):
        self.assertEqual(convert(0x7FC00000, F32, I32), (0, NV))
        self.assertEqual(convert(0x7F800000, F32, I32), (0, NV))                       # 2^32 wraps to 0
        self.assertEqual(convert(0x7F800000, F32, integer(32, True, True)), (0x7FFFFFFF, NV | SAT))
        self.assertEqual(convert(0xFF800000, F32, integer(32, True, True)), (0x80000000, NV | SAT))
        with self.assertRaises(ValueError):
            convert(0x7FC00000, F32, I32, pin=False)

    def test_int_to_fp_and_int_to_int(self):
        self.assertEqual(convert(0x7FFFFFFF, I32, F32), (f32(2147483648.0), NX))      # rounds to 2^31
        self.assertEqual(convert(16777217, I32, F32), (f32(16777216.0), NX))         # 2^24+1 -> 2^24 (even)
        self.assertEqual(convert(16777218, I32, F32), (f32(16777218.0), 0))          # exact
        self.assertEqual(convert(16777219, I32, F32), (f32(16777220.0), NX))         # tie -> even +4
        self.assertEqual(convert(-8, I32, F16), (0xC800, 0))
        self.assertEqual(convert(0xFFFFFFFF, U32, F32), (0x4F800000, NX))
        self.assertEqual(convert(0xFFFFFFFF, U32, F64), (f64(4294967295.0), 0))
        self.assertEqual(convert(300, I32, I8), (0x2C, 0))                             # wraps
        self.assertEqual(convert(300, I32, integer(8, True, True)), (0x7F, SAT))
        self.assertEqual(convert(-300, I32, integer(8, True, True)), (0x80, SAT))
        self.assertEqual(convert(-1, I32, U8), (0xFF, 0))                              # wraps, no NV for int->int
        self.assertEqual(convert(70000, I32, F16), (0x7C00, NX | OF))
        self.assertEqual(convert(70000, I32, fp("fp16", 2)), (0x7BFF, NX | OF))

    def test_frint_same_type(self):
        cases = {                                    # floor        nearbyint    ceil         trunc
            f32(2.5): (0x40000000, 0x40000000, 0x40400000, 0x40000000),
            f32(-2.5): (0xC0400000, 0xC0000000, 0xC0000000, 0xC0000000),
            f32(0.5): (0x00000000, 0x00000000, 0x3F800000, 0x00000000),
            f32(-0.5): (0xBF800000, 0x80000000, 0x80000000, 0x80000000),
            f32(-0.75): (0xBF800000, 0xBF800000, 0x80000000, 0x80000000),
            f32(-0.25): (0xBF800000, 0x80000000, 0x80000000, 0x80000000),
            f32(7.0): (0x40E00000,) * 4,
            f32(1e-40): (0x00000000, 0x00000000, 0x3F800000, 0x00000000),
            f32(-1e-40): (0xBF800000, 0x80000000, 0x80000000, 0x80000000),
            0x7F800000: (0x7F800000,) * 4,
            0xFF800000: (0xFF800000,) * 4,
            0x80000000: (0x80000000,) * 4,
            f32(2147483648.0): (0x4F000000,) * 4,
        }
        for raw, expected in cases.items():
            for mode, want in zip("mnpz", expected):
                self.assertEqual(frint(raw, F32, F32, mode), (want, 0), (hex(raw), mode))

    def test_frint_nan(self):
        self.assertEqual(frint(0x7F800001, F32, F32, "m"), (0x7FC00000, NV))
        self.assertEqual(frint(0x7FC00100, F32, F32, "m"), (0x7FC00000, 0))

    def test_frint_mixed_types(self):
        self.assertEqual(frint(f32(3.7), F32, F16, "m"), (0x4200, 0))       # floor 3 -> fp16 3.0
        self.assertEqual(frint(f32(3.7), F32, F16, "p"), (0x4400, 0))       # ceil 4
        self.assertEqual(frint(f32(1.5), F32, BF16, "m"), (0x3F80, 0))      # floor 1 -> bf16 1.0
        self.assertEqual(frint(f32(-0.5), F32, F16, "z"), (0x8000, 0))      # -0 keeps its sign
        self.assertEqual(frint(0x3E00, F16, F32, "p"), (0x40000000, 0))      # fp16 1.5 -> ceil 2.0
        self.assertEqual(frint(f32(1e10), F32, F16, "m")[1], NX | OF)       # not representable: rounds (assumption A3)

    def test_int_round_formulas(self):
        self.assertEqual([int_round(11, 2, m) for m in range(4)], [3, 3, 2, 3])     # 2.75
        self.assertEqual([int_round(10, 2, m) for m in range(4)], [3, 2, 2, 3])     # 2.5 tie: up -> 3, even -> 2
        self.assertEqual([int_round(-11, 2, m) for m in range(4)], [-3, -3, -3, -3])  # -2.75
        self.assertEqual([int_round(-10, 2, m) for m in range(4)], [-2, -2, -3, -3])  # -2.5 tie: up / even -> -2
        self.assertEqual([int_round(-5, 2, m) for m in range(4)], [-1, -1, -2, -1])   # -1.25
        self.assertEqual([int_round(12, 2, m) for m in range(4)], [3, 3, 3, 3])      # exact


class LayoutTests(unittest.TestCase):
    def test_packed_fp16(self):
        vals = list(range(1, 33))
        words = elements_to_words(vals, F16, 1)
        self.assertEqual(words[:2], [0x00020001, 0x00040003])
        self.assertEqual(words[8], 0x00120011)        # element 16 (square 1, 0,0): low half of word 8
        self.assertEqual(words_to_elements(words, F16, 1), vals)

    def test_unit_f32(self):
        vals = list(range(16))
        self.assertEqual(elements_to_words(vals, F32, 1), vals)
        self.assertEqual(ztt.square_index(2, 3), 11)

    def test_wide_f64(self):
        words = elements_to_words(list(range(1, 17)), F64, 2)
        self.assertEqual((words[2], words[3]), (2, 0))    # element 1 -> bits [64,128) -> reg 0 words 2..3
        self.assertEqual(words[8], 5)                     # element 4 -> reg 0 word 8
        self.assertEqual(words[16], 9)                    # element 8 -> register 1 word 0
        self.assertEqual(words_to_elements(words, F64, 2), list(range(1, 17)))

    def test_packed_i8(self):
        words = elements_to_words(list(range(64)), I8, 1)  # pack_factor 4: 64 elements per register
        self.assertEqual(words[0], 0x03020100)
        self.assertEqual(words[15], 0x3F3E3D3C)


if __name__ == "__main__":
    unittest.main()
