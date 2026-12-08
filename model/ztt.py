"""Independent golden model for Ztt v0.6 (AME) datatype semantics.

Pure integer arithmetic only (no ``struct`` / numpy / SoftFloat), so that the
oracle shares no floating-point code with the simulator's SoftFloat backend.
Rule citations refer to the Ztt v0.6 specification (sections 2.3, 2.4, 6.1,
6.2, and the per-instruction pages in chapter 6).

Covered
  * datatype descriptors: encode / decode / validate            2.4
  * IEEE-754 rounding for FP16, BF16, FP32, FP64, E4M3, E5M2    2.4.3, 6.2.3
  * conversions int<->int, int->fp, fp->fp, fp->int             6.1.3, 6.1.4, 6.2.2, 6.2.3
  * mfrint{m,n,p,z}.ew                                         6.34-6.37
  * tile <-> element layout for unit / packed / wide datatypes  2.3.1, 2.6

Profile (the gem5 build under test): AME_UNIT_DATATYPE_SIZE = 32, N = 4, so one
M register is 512 bits = 16 words and holds AME_NELEM = 16 logical elements of
a unit datatype.

Not specified by Ztt v0.6 (handled through explicit ``pin`` arguments so that a
test can choose "assert the spec" or "pin the implementation"):
  * the integer result of converting NaN or +-Inf (the spec mandates NV only)
  * the bit pattern of a canonical quiet NaN (RISC-V convention is assumed:
    positive sign, quiet bit set, zero payload)
  * the result of mfrint when the integral value is not representable in the
    destination datatype (the destination rounding field is assumed)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# --------------------------------------------------------------------------
# Flags (same classes and bit order as RISC-V fflags) - 3.2.5, 6.2.3
# --------------------------------------------------------------------------
NX = 0x01  # inexact
UF = 0x02  # underflow (tiny after rounding and inexact)
OF = 0x04  # overflow
DZ = 0x08  # divide by zero
NV = 0x10  # invalid
SAT = 0x20  # amexsat.SAT (not an amefflags bit; kept in the same accumulator)

FLAG_NAMES = {NX: "NX", UF: "UF", OF: "OF", DZ: "DZ", NV: "NV", SAT: "SAT"}


def flag_names(flags: int) -> str:
    return "|".join(n for b, n in FLAG_NAMES.items() if flags & b) or "-"


INT_ROUNDING = ("RNU", "RNE", "RDN", "ROD")        # 6.1.4
FP_ROUNDING = ("RNE", "RTZ", "RDN", "RUP", "RMM", "RNO")  # 2.4.3
UDS = 32          # AME_UNIT_DATATYPE_SIZE of the profile
N = 4             # sqrt(AME_NELEM)
REG_BITS = 512    # bits per M register
REG_WORDS = REG_BITS // 32


# --------------------------------------------------------------------------
# Datatypes - 2.4.1, 2.4.2, 2.4.3
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Dtype:
    kind: str            # "int" or "fp"
    bits: int
    signed: bool = False
    sat: bool = False
    iround: int = 0      # 0 RNU, 1 RNE, 2 RDN, 3 ROD       (int only)
    expw: int = 0        # exponent width                    (fp only)
    rnd: int = 0         # 0 RNE .. 5 RNO                    (fp only)
    inf: bool = False
    denorm: bool = False
    base: str = ""       # "fp16", "bf16", ... (fp only; for names and E4M3 rules)

    # --- geometry (2.3) ---
    @property
    def pack_factor(self) -> int:
        """Logical squares held by one M register."""
        return UDS // self.bits if self.bits < UDS else 1

    @property
    def group(self) -> int:
        """M registers that hold one logical square."""
        return 1 if self.bits <= UDS else self.bits // UDS

    @property
    def reg_bits(self) -> int:
        return REG_BITS * self.group

    @property
    def square_elements(self) -> int:
        return N * N

    @property
    def reg_elements(self) -> int:
        return REG_BITS // self.bits

    # --- fp fields ---
    @property
    def frac(self) -> int:
        return self.bits - self.expw - 1

    @property
    def bias(self) -> int:
        return (1 << (self.expw - 1)) - 1

    # --- naming ---
    @property
    def name(self) -> str:
        if self.kind == "int":
            s = ("i" if self.signed else "u") + str(self.bits)
            if self.sat:
                s += "sat"
            if self.iround:
                s += "_" + INT_ROUNDING[self.iround].lower()
            return s
        s = self.base
        if self.rnd:
            s += "_" + FP_ROUNDING[self.rnd].lower()
        return s

    def __str__(self) -> str:
        return self.name

    def descriptor(self) -> int:
        """The 32-bit AME datatype encoding (2.4.1)."""
        if self.kind == "int":
            return ((self.signed << 30) | (self.sat << 29) |
                    (self.iround << 27) | self.bits)
        return ((self.expw << 26) | (self.rnd << 22) | (self.inf << 21) |
                (self.denorm << 20) | (1 << 8) | self.bits)


# name -> (bits, exp width, has infinity)                        Table 5
FP_FORMATS = {
    "fp16": (16, 5, True),
    "bf16": (16, 8, True),
    "fp32": (32, 8, True),
    "fp64": (64, 11, True),
    "e4m3": (8, 4, False),   # OCP E4M3FN: no infinity, NaN = S.1111.111
    "e5m2": (8, 5, True),
}
INT_SIZES = (4, 8, 16, 32, 64, 128)


def fp(base: str, rnd: int = 0) -> Dtype:
    bits, expw, has_inf = FP_FORMATS[base]
    return Dtype("fp", bits, signed=True, expw=expw, rnd=rnd, inf=has_inf,
                 denorm=True, base=base)


def integer(bits: int, signed: bool = True, sat: bool = False,
            iround: int = 0) -> Dtype:
    return Dtype("int", bits, signed=signed, sat=sat, iround=iround)


def decode_descriptor(value: int) -> Dtype | None:
    """Decode a standard datatype descriptor; ``None`` when the encoding is
    zero, custom, reserved or otherwise unknown (6.1.3: unsupported)."""
    if value <= 0 or value >> 32 or value & (1 << 31):
        return None
    bits = value & 0xFF
    if not value & (1 << 8):                        # integer class
        if value & 0x07FFFE00 or bits not in INT_SIZES:
            return None
        return integer(bits, signed=bool(value & (1 << 30)),
                       sat=bool(value & (1 << 29)), iround=(value >> 27) & 3)
    if value & 0x000FFE00:                           # reserved 19:9
        return None
    rnd = (value >> 22) & 0xF
    if rnd > 5 or not value & (1 << 20):            # denorm must be 1 (Table 5)
        return None
    key = (bits, (value >> 26) & 0x1F, bool(value & (1 << 21)))
    for base, fmt in FP_FORMATS.items():
        if key == fmt:
            return fp(base, rnd)
    return None


_INT_NAME = re.compile(r"([iu])(4|8|16|32|64|128)(sat)?(?:_(rnu|rne|rdn|rod))?$")


def dtype_of(spec) -> Dtype:
    """Resolve a harness ``types`` entry: a Dtype, a raw descriptor (int or
    ``0x...`` string), or a type name such as fp16, bf16_rtz, i32, u8sat_rne."""
    if isinstance(spec, Dtype):
        return spec
    if isinstance(spec, int):
        dt = decode_descriptor(spec)
    else:
        s = str(spec)
        head, _, rnd = s.partition("_")
        if head in FP_FORMATS:
            return fp(head, FP_ROUNDING.index(rnd.upper()) if rnd else 0)
        m = _INT_NAME.match(s)
        if m:
            return integer(int(m.group(2)), m.group(1) == "i", bool(m.group(3)),
                           INT_ROUNDING.index(m.group(4).upper()) if m.group(4) else 0)
        dt = decode_descriptor(int(s, 16)) if s.lower().startswith("0x") else None
    if dt is None:
        raise ValueError(f"not a standard datatype: {spec!r}")
    return dt


# --------------------------------------------------------------------------
# IEEE-754 formats: classification and exact decoding
# --------------------------------------------------------------------------
def fp_classify(raw: int, dt: Dtype) -> str:
    """zero | subnormal | normal | inf | nan"""
    exp = (raw >> dt.frac) & ((1 << dt.expw) - 1)
    frac = raw & ((1 << dt.frac) - 1)
    top = (1 << dt.expw) - 1
    if exp == top:
        if dt.base == "e4m3":
            return "nan" if frac == (1 << dt.frac) - 1 else "normal"
        if frac == 0:
            return "inf" if dt.inf else "normal"
        return "nan"
    if exp == 0:
        return "subnormal" if frac else "zero"
    return "normal"


def fp_exact(raw: int, dt: Dtype) -> tuple[bool, int, int]:
    """Decode a finite value to ``(-1)**neg * mant * 2**exp2`` (mant >= 0)."""
    exp = (raw >> dt.frac) & ((1 << dt.expw) - 1)
    frac = raw & ((1 << dt.frac) - 1)
    if exp == 0:
        return bool(raw >> (dt.bits - 1)), frac, 1 - dt.bias - dt.frac
    return (bool(raw >> (dt.bits - 1)), (1 << dt.frac) | frac,
            exp - dt.bias - dt.frac)


def fp_is_signaling(raw: int, dt: Dtype) -> bool:
    if dt.base == "e4m3":
        return False            # E4M3FN has a single NaN encoding (assumption A2)
    return fp_classify(raw, dt) == "nan" and not raw & (1 << (dt.frac - 1))


def fp_parts(raw: int, dt: Dtype) -> tuple[bool, int, int]:
    return bool(raw >> (dt.bits - 1)), (raw >> dt.frac) & ((1 << dt.expw) - 1), \
        raw & ((1 << dt.frac) - 1)


def fp_from_parts(neg: bool, exp: int, frac: int, dt: Dtype) -> int:
    return ((int(neg) << (dt.bits - 1)) | (exp << dt.frac) | frac)


def canonical_nan(dt: Dtype) -> int:
    """Canonical quiet NaN of ``dt`` (assumption A1: RISC-V convention)."""
    top = (1 << dt.expw) - 1
    frac = (1 << dt.frac) - 1 if dt.base == "e4m3" else 1 << (dt.frac - 1)
    return fp_from_parts(False, top, frac, dt)


def max_finite(dt: Dtype, neg: bool = False) -> int:
    if dt.base == "e4m3":
        return fp_from_parts(neg, (1 << dt.expw) - 1, (1 << dt.frac) - 2, dt)
    return fp_from_parts(neg, (1 << dt.expw) - 2, (1 << dt.frac) - 1, dt)


def min_subnormal(dt: Dtype, neg: bool = False) -> int:
    return fp_from_parts(neg, 0, 1, dt)


def infinity(dt: Dtype, neg: bool = False) -> int:
    if not dt.inf:                       # 6.2.3: saturate instead
        return max_finite(dt, neg)
    return fp_from_parts(neg, (1 << dt.expw) - 1, 0, dt)


# --------------------------------------------------------------------------
# Rounding of an exact value to a float datatype - 6.2.3
# --------------------------------------------------------------------------
RNE, RTZ, RDN, RUP, RMM, RNO = range(6)


def round_to_fp(neg: bool, mant: int, exp2: int, dt: Dtype) -> tuple[int, int]:
    """Round ``(-1)**neg * mant * 2**exp2`` (mant >= 0) once to ``dt`` using
    ``dt.rnd``.  Returns ``(raw, flags)`` with NX / UF / OF accrued."""
    if mant < 0:
        raise ValueError("mant must be non-negative")
    sign = int(neg) << (dt.bits - 1)
    if mant == 0:
        return sign, 0
    p = dt.frac + 1
    emin = 1 - dt.bias
    e = exp2 + mant.bit_length() - 1           # exponent of the leading bit
    quantum = max(e, emin) - (p - 1)           # weight of the result LSB
    d = quantum - exp2                         # discarded bits
    if d <= 0:
        sig, dropped = mant << -d, 0
    else:
        sig, dropped = mant >> d, mant & ((1 << d) - 1)
    inexact = dropped != 0
    r = dt.rnd
    if inexact and r != RNO:
        half = 1 << (d - 1)
        if ((r == RNE and (dropped > half or (dropped == half and sig & 1))) or
                (r == RDN and neg) or (r == RUP and not neg) or
                (r == RMM and dropped >= half)):
            sig += 1
    flags = 0
    if e < emin:                               # subnormal candidate
        if sig < 1 << (p - 1):
            expf, frac = 0, sig
        else:                                  # rounded up to the min normal
            expf, frac = 1, 0
    else:
        if sig == 1 << p:
            sig, e = sig >> 1, e + 1
        expf, frac = e + dt.bias, sig - (1 << (p - 1))
    if inexact and r == RNO:                   # round-to-odd: jam the LSB
        frac |= 1
    top = (1 << dt.expw) - 1
    overflow = expf >= top and (
        dt.base == "e4m3" and (expf > top or frac > (1 << dt.frac) - 2)
        or dt.base != "e4m3")
    if overflow:
        flags |= OF | NX
        to_inf = dt.inf and (r in (RNE, RMM) or (r == RUP and not neg)
                             or (r == RDN and neg))
        return (infinity(dt, neg) if to_inf else max_finite(dt, neg)), flags
    if inexact:
        flags |= NX
        if expf == 0:                          # tiny after rounding
            flags |= UF
    return sign | (expf << dt.frac) | frac, flags


def int_round(value: int, d: int, mode: int) -> int:
    """Round ``value / 2**d`` to an integer with an integer rounding mode,
    implemented exactly as the formulas of 6.1.4 (Python's ``>>`` on negative
    ints is the arithmetic shift of an infinite two's-complement value)."""
    if d <= 0:
        return value << -d
    q = value >> d
    low = value & ((1 << d) - 1)
    if not low:
        return q
    if mode == 0:                              # RNU
        return q + ((value >> (d - 1)) & 1)
    if mode == 1:                              # RNE
        top = (value >> (d - 1)) & 1
        rest = 0 if d == 1 else value & ((1 << (d - 1)) - 1)
        return q + int(bool(top) and (rest != 0 or q & 1))
    if mode == 2:                              # RDN
        return q
    return q | 1                               # ROD


# --------------------------------------------------------------------------
# Integer representation - 6.2.2
# --------------------------------------------------------------------------
def int_range(dt: Dtype) -> tuple[int, int]:
    if dt.signed:
        h = 1 << (dt.bits - 1)
        return -h, h - 1
    return 0, (1 << dt.bits) - 1


def int_value(raw: int, dt: Dtype) -> int:
    raw &= (1 << dt.bits) - 1
    if dt.signed and raw >> (dt.bits - 1):
        return raw - (1 << dt.bits)
    return raw


def represent_int(value: int, dt: Dtype) -> tuple[int, int]:
    """Write the integer ``value`` as datatype ``dt``: a saturating datatype
    clamps and sets SAT, otherwise the low bits are retained."""
    lo, hi = int_range(dt)
    if dt.sat and value < lo:
        return lo & ((1 << dt.bits) - 1), SAT
    if dt.sat and value > hi:
        return hi, SAT
    return value & ((1 << dt.bits) - 1), 0


def int_to_fp(value: int, dt: Dtype) -> tuple[int, int]:
    return round_to_fp(value < 0, abs(value), 0, dt)


def fp_to_int(raw: int, src: Dtype, dst: Dtype, pin: bool = True) -> tuple[int, int]:
    """Float -> integer conversion.  For NaN / +-Inf the spec mandates NV but
    not the result; with ``pin`` the result is the simulator's documented
    choice (0 for NaN, the out-of-range value +-2**bits for Inf) so that a test
    can pin it explicitly rather than silently assume it."""
    cls = fp_classify(raw, src)
    flags = 0
    if cls == "nan":
        value = 0 if pin else None
        flags |= NV
    elif cls == "inf":
        value = -(1 << dst.bits) if raw >> (src.bits - 1) else (1 << dst.bits)
        flags |= NV
        if not pin:
            value = None
    else:
        neg, mant, exp2 = fp_exact(raw, src)
        d = max(0, -exp2)
        scaled = mant << (exp2 + d)
        value = int_round(-scaled if neg else scaled, d, dst.iround)
        if d and scaled & ((1 << d) - 1):
            flags |= NX
    if value is None:
        raise ValueError("result of this conversion is not specified by Ztt v0.6")
    lo, hi = int_range(dst)
    if value < lo or value > hi:
        flags |= NV
    raw_out, sat = represent_int(value, dst)
    return raw_out, flags | sat


def fp_to_fp(raw: int, src: Dtype, dst: Dtype) -> tuple[int, int]:
    cls = fp_classify(raw, src)
    if cls == "nan":
        return canonical_nan(dst), NV if fp_is_signaling(raw, src) else 0
    if cls == "inf":
        return infinity(dst, raw >> (src.bits - 1)), (0 if dst.inf else NX | OF)
    neg, mant, exp2 = fp_exact(raw, src)
    return round_to_fp(neg, mant, exp2, dst)


def convert(raw: int, src: Dtype, dst: Dtype, pin: bool = True) -> tuple[int, int]:
    """One element conversion (mconv.ew semantics): returns ``(raw, flags)``."""
    raw &= (1 << src.bits) - 1
    if src.kind == "int" and dst.kind == "int":
        return represent_int(int_value(raw, src), dst)
    if src.kind == "int" and dst.kind == "fp":
        return int_to_fp(int_value(raw, src), dst)
    if src.kind == "fp" and dst.kind == "fp":
        return fp_to_fp(raw, src, dst)
    return fp_to_int(raw, src, dst, pin)


# --------------------------------------------------------------------------
# mfrint{m,n,p,z}.ew - 6.34-6.37
# --------------------------------------------------------------------------
FRINT = {"m": RDN, "n": RNE, "p": RUP, "z": RTZ}


def frint(raw: int, src: Dtype, dst: Dtype, mode: str) -> tuple[int, int]:
    """Round to integral in the *source* precision toward ``mode`` (this
    direction overrides the destination rounding field, 6.34), then place the
    result in ``dst``.  Infinity is unchanged, zero keeps its sign, and a
    representable integral result is exact (no flags)."""
    r = FRINT[mode]
    raw &= (1 << src.bits) - 1
    cls = fp_classify(raw, src)
    neg_in = bool(raw >> (src.bits - 1))
    if cls == "nan":
        return canonical_nan(dst), NV if fp_is_signaling(raw, src) else 0
    if cls == "inf":
        return infinity(dst, neg_in), (0 if dst.inf else NX | OF)
    neg, mant, exp2 = fp_exact(raw, src)
    if mant == 0:
        result, negative_zero = 0, neg
    else:
        if exp2 < 0:
            q, rem = divmod(mant, 1 << -exp2)
            half = 1 << (-exp2 - 1)
        else:
            q, rem, half = mant << exp2, 0, 0
        if rem:                                   # |value| = q + rem / 2**-exp2
            if r == RDN:                          # floor(-q - f) = -(q + 1)
                q += neg
            elif r == RUP:                        # ceil of a negative is -q
                q += not neg
            elif r == RNE:
                q += rem > half or (rem == half and q & 1)
        result = -q if neg else q
        negative_zero = neg and result == 0
    if dst.kind == "int":                         # not a legal mfrint tuple
        raw_out, sat = represent_int(result, dst)
        return raw_out, sat
    out, flags = int_to_fp(result, dst)
    if negative_zero:
        out |= 1 << (dst.bits - 1)
    return out, flags


# --------------------------------------------------------------------------
# Layout: tile words <-> logical elements - 2.3.1, 2.6
# --------------------------------------------------------------------------
def elements_to_words(values, dt: Dtype, nregs: int) -> list[int]:
    """Pack ``nregs * dt.reg_elements`` elements into ``16 * nregs`` words.
    Element e occupies bits [e*bits, (e+1)*bits) of the little-endian register
    image (2.6: first element in the low bits, elements back to back)."""
    need = nregs * dt.reg_elements
    if len(values) != need:
        raise ValueError(f"expected {need} elements for {nregs} x {dt}, got {len(values)}")
    acc = 0
    mask = (1 << dt.bits) - 1
    for e, v in enumerate(values):
        acc |= (int(v) & mask) << (e * dt.bits)
    words = [0] * (REG_WORDS * nregs)
    for w in range(len(words)):
        words[w] = acc & 0xFFFFFFFF
        acc >>= 32
    return words


def words_to_elements(words, dt: Dtype, nregs: int) -> list[int]:
    if len(words) != REG_WORDS * nregs:
        raise ValueError(f"expected {REG_WORDS * nregs} words, got {len(words)}")
    acc = 0
    for w in reversed(words):
        acc = (acc << 32) | (int(w) & 0xFFFFFFFF)
    mask = (1 << dt.bits) - 1
    return [(acc >> (e * dt.bits)) & mask for e in range(nregs * dt.reg_elements)]


def square_index(row: int, col: int, square: int = 0) -> int:
    """Logical element index of (row, col) in square ``square`` (row major)."""
    return square * N * N + row * N + col


def span_registers(dt: Dtype, nsq: int) -> int:
    """M registers that hold ``nsq`` logical squares of ``dt`` (2.3.2)."""
    return nsq // dt.pack_factor if dt.pack_factor > 1 else nsq * dt.group
