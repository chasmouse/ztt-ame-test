#!/usr/bin/env python3
"""Inject controlled-mutation switches into a copy of the AME_gem5 source tree.

    python3 mutants/apply_mutants.py --check ~/ztt-gem5-mut   # verify anchors only
    python3 mutants/apply_mutants.py        ~/ztt-gem5-mut   # apply (in place) + write manifest.json

Every mutation point is wrapped as ``ZTTM(id, normal, mutated)``; the mutant
``id`` is selected at run time with the environment variable ``ZTT_MUTANT=<id>``
(default: unmodified behaviour).  One build therefore serves all mutants.

The mutation operators follow MutaKernel_v2 (src/mutengine, 16 operators in
four families A/B/C/D, each mapped to one fault class) transferred to the
instruction semantics of the 20 instructions under test; three Ztt-specific
classes are added where an instruction-set simulator has no CUDA analogue
(flags, datatype-tuple gating, report ordering).  See mutants/README.md.

Anchors are whitespace-insensitive (runs of whitespace match each other) and
each must occur exactly the expected number of times in its region; otherwise
nothing is written.

Conventions of the .isa files that the replacements must respect:
  * ``{{ ... }}`` is a code literal that ends at the first ``}}`` -> never
    introduce ``}}`` or ``{{`` inside one;
  * ``output`` blocks are ``%``-templated and format bodies fill their ``'''``
    strings with ``%`` -> a literal C++ ``%`` is written ``%%`` there;
  * ``{``/`}`` inside ``'''`` C++ strings are single braces.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ISA = "src/arch/riscv/isa"
CONF, ARITH, MV, DEC = (f"{ISA}/formats/ztt_conf.isa", f"{ISA}/formats/ztt_arith.isa",
                        f"{ISA}/formats/ztt_mv.isa", f"{ISA}/decoder.isa")


@dataclass
class Edit:
    """One replacement site.  ``op``, ``fault``, ``scope`` and ``what`` may be a
    single value or a dict keyed by mutant id."""
    ids: list
    op: object
    fault: object
    scope: object
    what: object
    file: str
    anchor: str             # whitespace-normalised text to find
    repl: object            # replacement text (whitespace as given), or {match index: text}
    count: int = 1          # expected number of matches in the region
    pick: list = field(default_factory=list)   # 0-based matches to replace (all when empty)
    region: tuple = ()      # (start marker, end marker), whitespace-normalised


def flex(text: str) -> str:
    return r"\s+".join(re.escape(t) for t in text.split())


def balance(text: str) -> tuple:
    """Net number of (round) and {curly} brackets opened by ``text``."""
    return text.count("(") - text.count(")"), text.count("{") - text.count("}")


def per(v, i):
    return v[i] if isinstance(v, dict) else v


# --------------------------------------------------------------------------- scopes
CONV = ["mconv.ew", "mpack.ew.x", "munpack.ew.x",
        "mfrintm.ew", "mfrintn.ew", "mfrintp.ew", "mfrintz.ew"]
BCAST = ["mcolbcast.ew.x", "mrowbcast.ew.x"]
FRINT = ["mfrintm.ew", "mfrintn.ew", "mfrintp.ew", "mfrintz.ew"]
TO_M = ["mmove8.m.x", "mmove16.m.x", "mmove32.m.x", "mmove64.m.x"]
FROM_M = ["mmove8.x.m", "mmove16.x.m", "mmove32.x.m", "mmove64.x.m"]
WIDE = ["mmov.m.a", "mmov.a.m", "mmov.m.m", "mconv.ew", "mpack.ew.x", "munpack.ew.x"] + BCAST
COMMIT = ["munpack.ew.x"] + BCAST
ALL = WIDE + FRINT + TO_M + FROM_M
RD_LAYOUT = ["mconv.ew", "mmov.a.m"] + BCAST
WR_LAYOUT = ["mconv.ew", "munpack.ew.x", "mmov.m.a"] + BCAST
MULTI_SITE = {161, 165, 164}       # one mutant, injected on both the read and the write side

# --------------------------------------------------------------------------- regions
R_CONV = ("zttConvertElement(unsigned __int128 raw, const ZttTypeInfo &sourceType,", "inline unsigned __int128")
R_WIDE = ("zttWideToRaw(ZttWideInt value, const ZttTypeInfo &type, ZttFpEnv &fpEnv)", "inline ZttWideInt")
R_FRINT = ("if (op == ZttElemwiseOp::FrintM || op == ZttElemwiseOp::FrintN ||", "// These are the only operations implemented by this destination-domain")
R_AXIS = ("def format ZttAxisScalarOp(column, broadcast, *flags) {{", "def format ZttArithUnaryOp(code, *flags) {{")
R_SFCVT = ("zttSoftFloatConvert(unsigned __int128 raw, const ZttTypeInfo &source,", "enum class ZttSoftBinaryOp : uint8_t")
R_RINCR = ("zttRoundIncrement(long double fractional, uint64_t integral, bool negative,", "zttFloatMaxFiniteBits(const ZttTypeInfo &type, bool negative)")
R_DECODE = ("zttDecodeType(ExecContext *xc, RegVal raw, ZttTypeInfo &info)", "zttTypeCanExecute(const ZttTypeInfo &type)")
R_PACK = ("zttPackFactor(ExecContext *xc, const ZttTypeInfo &type, uint32_t &factor)", "zttGroupSize(ExecContext *xc, const ZttTypeInfo &type, uint32_t &groupSize)")
R_PHYS = ("zttPhysicalMRegBits(ExecContext *xc, uint32_t len)", "zttSnapshotMOperand(")
R_GROUP = ("zttGroupSize(ExecContext *xc, const ZttTypeInfo &type, uint32_t &groupSize)", "zttMSpan(uint32_t base, uint32_t squareCount, uint32_t packFactor,")
R_SPAN = ("zttMSpan(uint32_t base, uint32_t squareCount, uint32_t packFactor,", "using ZttMRegArray")
R_UN = ("zttSetUnsupported(ExecContext *xc)", "zttCheckStructuralReg(ExecContext *xc, uint32_t idx, bool accumulator)")
R_COMMIT = ("zttCommitMOperand(ExecContext *xc, uint32_t base, uint32_t span,", "zttReadMOperandElement(")
R_READ = ("zttReadMOperandElement(", "zttWriteMOperandElement(")
R_WRITE = ("zttWriteMOperandElement(", "zttPackedTileFits(ExecContext *xc, const ZttTypeInfo &type, uint32_t len,")
R_TILESQ = ("zttReadTileSquareElement(const RiscvISA::MatRegContainer &source,", "zttWriteTileElement(RiscvISA::MatRegContainer &reg,")
R_WRITESQ = ("zttWriteTileSquareElement(RiscvISA::MatRegContainer &reg,", "zttExtractMOperandSquare(const ZttMRegArray &regs, uint64_t physicalBits,")
R_EXTRACT = ("zttExtractMOperandSquare(const ZttMRegArray &regs, uint64_t physicalBits,", "zttInsertMOperandSquare(ZttMRegArray &regs, uint64_t physicalBits,")
R_INSERT = ("zttInsertMOperandSquare(ZttMRegArray &regs, uint64_t physicalBits,", "zttSignedValue(unsigned __int128 raw, uint32_t bits)")
R_MPACK = ("ZttPackV06Op::ztt_mpack_ew_x({{", "ZttPackV06Op::ztt_munpack_ew_x({{")
R_MUNPACK = ("ZttPackV06Op::ztt_munpack_ew_x({{", "ZttArithBinaryOp::ztt_mldexp_ew(Ldexp);")
R_MCONV = ("ZttConvertOp::ztt_mconv_ew({{", "ZttArithUnaryNamedOp::ztt_mcos_ew(")
R_MMOV_MA = ("ZttAccToMatOp::ztt_mmov_m_a({{", "ZttMatToAccOp::ztt_mmov_a_m({{")
R_MMOV_AM = ("ZttMatToAccOp::ztt_mmov_a_m({{", "ZttTileMoveOp::ztt_mmov_m_m({{")
R_MMOV_MM = ("ZttTileMoveOp::ztt_mmov_m_m({{", "ZttArithUnaryNamedOp::ztt_mprefixadd_col(")
R_TOM = ("def format ZttFixedMoveToMOp(width, *flags) {{", "def format ZttFixedMoveFromMOp(width, *flags) {{")
R_FROM = ("def format ZttFixedMoveFromMOp(width, *flags) {{", "def format ZttConvertOp(code, *flags) {{")

# --------------------------------------------------------------------------- operators
# MutaKernel_v2 (16): A classical arithmetic / B parallel semantics / C ML numerical / D broadcast & layout
ARITH_R, RELOP, CONST = "arith_replace", "relop_replace", "const_perturb"
IDX, SYNC, BOUND, LAUNCH = "index_replace", "sync_remove", "mask_boundary", "launch_config_mutate"
STAB, EPS, SCALE, INIT = "stab_remove", "epsilon_modify", "scale_modify", "init_modify"
PREC, CAST, REDORD, BCAST_OP, LAYOUT = ("acc_downgrade", "cast_remove", "reduction_reorder",
                                        "broadcast_unsafe", "layout_assume")
# Ztt-specific (ISS-level, no CUDA analogue)
FLAGS, TUPLE, ORDER = "zt_flags", "zt_tuple", "zt_report_order"

NV = "zttAccrueFpFlags(fpEnv, ZttFpFlagNV);"
NVM = "ZTTM(%d, zttAccrueFpFlags(fpEnv, ZttFpFlagNV), (void) 0);"
TRAP = ('return ZTTM(%d, Fault(NoFault), Fault(std::make_shared<IllegalInstFault>('
        '"AME unsupported datatype tuple", machInst)));')       # NoFault is nullptr: give both branches the Fault type
SLOT = "const uint32_t slot = zttSlot & (factor - 1);"
SLOTM = ("const uint32_t slot = ZTTM(%d, ZTTM(%d, zttSlot & (factor - 1), (zttSlot + 1) & (factor - 1)), "
         "static_cast<uint32_t>(zttSlot));")
MISMATCH = "if (zttDestType != zttSrcType) {"
MISMATCHM = "if (ZTTM(%d, zttDestType != zttSrcType, false)) {"
PACKED_GATE = "if (packFactor > RiscvISA::NumZttAccRegs) {"
PACKED_GATEM = "if (ZTTM(%d, packFactor > RiscvISA::NumZttAccRegs, false)) {"
UNSUPPORTED = "destType.isFloating != srcType.isFloating) { zttSetUnsupported(xc); return NoFault; }"
UNSUPPORTEDM = "ZTTM(%d, destType.isFloating != srcType.isFloating, false)) { zttSetUnsupported(xc); " + TRAP + " }"
# mmove templates: N = 4, UDS = 32 bits (the fixed profile of the harness) -> row = 4 x 8 elements of 32 bits
POS_TO = ("static_cast<uint64_t>(zttPosition) %% elementCount64); auto bytes = zttDestReg.as<uint8_t>(); "
          "const uint32_t row = pos / rowElements; const uint64_t baseBit = uint64_t(pos %% rowElements) * elemBits;")
POS_FROM = ("static_cast<uint64_t>(zttPosition) %% elementCount64); auto source = zttSrcReg; "
            "auto bytes = source.as<uint8_t>(); const uint32_t row = pos / rowElements; "
            "const uint64_t baseBit = uint64_t(pos %% rowElements) * elemBits;")
# mmove templates: the ids are %d placeholders filled per width by the argument
# tuples below (order of the % conversions: width, then site by site)
POS_TO_M = POS_TO.replace("%% elementCount64);", "%% ZTTM(@A@, elementCount64, elementCount64 - 1));").replace(
    "pos %% rowElements)", "pos %% rowElements ^ ZTTM(@B@, 0u, 1u))")
POS_FROM_M = POS_FROM.replace("%% elementCount64);", "%% ZTTM(@A@, elementCount64, elementCount64 - 1));").replace(
    "pos %% rowElements)", "pos %% rowElements ^ ZTTM(@B@, 0u, 1u))")
LOOP_TO = "for (uint32_t bit = 0; bit < elemBits; ++bit) { const uint64_t offset = baseBit + bit; uint8_t &byte = bytes[row][offset / 8];"
LOOP_FROM = "for (uint32_t bit = 0; bit < elemBits; ++bit) { const uint64_t offset = baseBit + bit; const uint8_t byte = bytes[row][offset / 8];"
LOOP_M = ("for (uint32_t bit = 0; bit < ZTTM(@A@, elemBits, elemBits / 2); ++bit) { "
          "const uint64_t offset = baseBit + ZTTM(@B@, bit, elemBits - 1u - bit); ")
# @A@/@B@ mark the two ids of a site; they become %d placeholders that the argument tuples fill
POS_TO_M, POS_FROM_M, LOOP_M = (t.replace("@A@", "%d").replace("@B@", "%d")
                                for t in (POS_TO_M, POS_FROM_M, LOOP_M))


def sub(d: dict, ids) -> dict:
    return {i: d[i] for i in ids}
# .isa code literals end at "}}": the argument tuples avoid braces
KMAP = "dict([(8, 0), (16, 1), (32, 2), (64, 3)])"
TO_ARGS = "''' % tuple([width] + [n + " + KMAP + "[width] for n in (520, 524, 532, 528)])"
FROM_ARGS = ("''' % tuple([width] + [n + " + KMAP + "[width] for n in (540, 544, 552, 548)] + "
             "[(556 + " + KMAP + "[width]) if width < 64 else 0])")


def mmove_spec(base, names, first, second, third, fourth):
    """Per-id operator / fault class / scope / description for one mmove template."""
    op, fault, scope, what = {}, {}, {}, {}
    for k, name in enumerate(names):
        w = name[5:].split(".")[0]
        for off, (o, f, text) in enumerate((first, second, third, fourth)):
            op[base + 4 * off + k], fault[base + 4 * off + k] = o, f
            scope[base + 4 * off + k] = [name]
            what[base + 4 * off + k] = f"mmove{w}: {text}"
    return op, fault, scope, what


TO_SPEC = mmove_spec(520, TO_M,
                     (BOUND, "F-BOUND", "position modulus off by one (last element unreachable)"),
                     (IDX, "F-IDX", "element index swapped with its neighbour (column bit 0 flipped)"),
                     (LAYOUT, "F-LAYOUT", "bit order of the moved element reversed"),
                     (LAUNCH, "F-LAUNCH", "only the lower half of the element bits moved"))
FROM_SPEC = mmove_spec(540, FROM_M,
                       (BOUND, "F-BOUND", "position modulus off by one (last element unreachable)"),
                       (IDX, "F-IDX", "element index swapped with its neighbour (column bit 0 flipped)"),
                       (LAYOUT, "F-LAYOUT", "bit order of the read element reversed"),
                       (LAUNCH, "F-LAUNCH", "only the lower half of the element bits read"))
SIGN_SPEC = tuple({556 + k: v for k, v in enumerate(x)} for x in (
    [ARITH_R] * 3, ["F-ARITH"] * 3, [[n] for n in FROM_M[:3]],
    [f"mmove{n[5:].split('.')[0]}: value sign-extended from the element width instead of zero-extended"
     for n in FROM_M[:3]]))


EDITS: list[Edit] = [
    # ---------------- shared: element conversion zttConvertElement ----------------
    Edit([101], CAST, "F-CAST", CONV, "float->float (SoftFloat): no conversion, raw bits copied", ARITH,
         "return zttSoftFloatConvert(raw, sourceType, destType, fpEnv);",
         "return ZTTM(101, zttSoftFloatConvert(raw, sourceType, destType, fpEnv), raw & zttBitMask128(destType.bits));", region=R_CONV),
    Edit([102], CAST, "F-CAST", CONV, "int->int: no conversion, raw bits copied", ARITH,
         "return zttWideToRaw( zttWideInteger(raw, sourceType), destType, fpEnv);",
         "return ZTTM(102, zttWideToRaw(zttWideInteger(raw, sourceType), destType, fpEnv), raw & zttBitMask128(destType.bits));", region=R_CONV),
    Edit([103, 104], CAST, "F-CAST / F-ARITH", CONV,
         {103: "float->int: never rounds (always truncates)", 104: "float->int: rounds away from zero on every inexact value"}, ARITH,
         "if (roundUp) ++magnitude;",
         "if (ZTTM(104, ZTTM(103, roundUp, false), remainder != 0)) ++magnitude;", region=R_CONV),
    Edit([107, 109, 116], FLAGS, "F-FLAG", CONV,
         {107: "float->int of NaN or +-Inf: NV not raised", 109: "float->int out of range: NV not raised",
          116: "float->float (host long double path): signalling NaN does not raise NV"}, ARITH, NV,
         {0: NVM % 116, 1: NVM % 107, 2: NVM % 107, 3: NVM % 109}, count=4, region=R_CONV),
    Edit([108], CONST, "F-CONST", CONV, "float->int of +-Inf yields 0 instead of the overflow value", ARITH,
         "return zttWideToRaw(overflow, destType, fpEnv);",
         "return zttWideToRaw(ZTTM(108, overflow, ZttWideInt(0)), destType, fpEnv);", region=R_CONV),
    Edit([110], FLAGS, "F-FLAG", CONV, "float->int inexact: NX not raised", ARITH,
         "if (remainder) zttAccrueFpFlags(fpEnv, ZttFpFlagNX);",
         "if (ZTTM(110, remainder, false)) zttAccrueFpFlags(fpEnv, ZttFpFlagNX);", region=R_CONV),
    Edit([111, 112, 118], {111: RELOP, 112: RELOP, 118: EPS}, "F-RELOP / F-EPS", CONV,
         {111: "float->int RNU: positive ties stay (>= becomes >)", 112: "float->int RNU: negative ties toward zero (> becomes >=)",
          118: "float->int RNU: tie threshold of positive values moved one unit down (remainder == half - 1 rounds up)"}, ARITH,
         "(negative ? remainder > half : remainder >= half) :",
         "(negative ? ZTTM(112, remainder > half, remainder >= half) : ZTTM(111, ZTTM(118, remainder >= half, remainder >= half - 1), remainder > half)) :", region=R_CONV),
    Edit([113], CONST, "F-CONST", CONV, "float->int RNE: ties to odd instead of even", ARITH,
         "(remainder == half && (magnitude & 1))) :",       # magnitude is a boost expression: no implicit bool in ?:
         "(remainder == half && ZTTM(113, (magnitude & 1) != 0, (magnitude & 1) == 0))) :", region=R_CONV),
    Edit([114], RELOP, "F-RELOP", CONV, "float->int RDN: truncates toward zero", ARITH,
         "ZttIntegerRoundingMode::Rdn ? negative :",
         "ZttIntegerRoundingMode::Rdn ? ZTTM(114, negative, false) :", region=R_CONV),
    Edit([115], CAST, "F-CAST", CONV, "float->int ROD: truncates instead of round-to-odd", ARITH,
         "!(magnitude & 1) : false);", "ZTTM(115, !(magnitude & 1), false) : false);", region=R_CONV),
    Edit([105], CAST, "F-CAST", CONV, "saturating integer destination: saturation ignored (result wraps)", ARITH,
         "type.saturating && value", "ZTTM(105, type.saturating, false) && value", count=2, region=R_WIDE),
    Edit([106], FLAGS, "F-FLAG", CONV, "saturating integer destination: value clamped but amexsat.SAT not raised", ARITH,
         "zttAccrueSaturation(fpEnv);", "ZTTM(106, zttAccrueSaturation(fpEnv), (void) 0);", count=2, region=R_WIDE),
    # ---------------- shared: SoftFloat conversion and rounding decision ----------------
    Edit([126], CAST, "F-CAST", CONV + ["mmov.m.m"], "SoftFloat conversion always rounds to nearest even (destination rounding ignored)", CONF,
         "fpEnv.setRounding(dest.rounding);", "fpEnv.setRounding(ZTTM(126, dest.rounding, ZttRoundingMode::Rne));", region=R_SFCVT),
    Edit([130], FLAGS, "F-FLAG", CONV, "spurious NX on every SoftFloat conversion (the BUG-001 pattern)", CONF,
         "const uint64_t value = static_cast<uint64_t>(raw);",
         "if (ZTTM(130, false, true)) fpEnv.accrueFpFlags(ZttFpFlagNX);\n    const uint64_t value = static_cast<uint64_t>(raw);", region=R_SFCVT),
    Edit([128], STAB, "F-STAB", CONV, "NaN not canonicalised: payload propagated", CONF,
         "return zttSoftFloatCanonicalNaN(dest);",
         "return ZTTM(128, zttSoftFloatCanonicalNaN(dest), raw & zttBitMask128(dest.bits));", region=R_SFCVT),
    Edit([129], FLAGS, "F-FLAG", CONV, "signalling NaN: NV not raised", CONF,
         "if (zttSoftFloatIsSignalingNaN(raw, source)) fpEnv.accrueFpFlags(ZttFpFlagNV);",
         "if (zttSoftFloatIsSignalingNaN(raw, source)) ZTTM(129, fpEnv.accrueFpFlags(ZttFpFlagNV), (void) 0);", region=R_SFCVT),
    Edit([127], PREC, "F-PREC-ACC", CONV, "FP64->FP16 double rounding through FP32 (the BUG-002 mechanism)", CONF,
         "return f64_to_f16(float64_t{value}).v;",
         "return ZTTM(127, f64_to_f16(float64_t{value}).v, f32_to_f16(f64_to_f32(float64_t{value})).v);", region=R_SFCVT),
    Edit([124, 119], {124: RELOP, 119: EPS}, "F-RELOP / F-EPS", CONV,
         {124: "zttRoundIncrement RMM: ties to even", 119: "zttRoundIncrement RMM: tie threshold moved 2^-40 ulp down"}, CONF,
         "case ZttRoundingMode::Rmm: return fractional >= 0.5L;",
         "case ZttRoundingMode::Rmm: return ZTTM(124, ZTTM(119, fractional >= 0.5L, fractional >= 0.5L - 9.094947017729282e-13L), fractional > 0.5L || (fractional == 0.5L && (integral & 1)));", region=R_RINCR),
    Edit([121, 123], RELOP, "F-RELOP", CONV, {121: "zttRoundIncrement RNE: ties away from zero", 123: "zttRoundIncrement RTZ rounds up"}, CONF,
         "case ZttRoundingMode::Rne: return fractional > 0.5L || (fractional == 0.5L && (integral & 1)); case ZttRoundingMode::Rtz: return false;",
         "case ZttRoundingMode::Rne: return ZTTM(121, fractional > 0.5L || (fractional == 0.5L && (integral & 1)), fractional >= 0.5L);\n"
         "    case ZttRoundingMode::Rtz: return ZTTM(123, false, fractional >= 0.5L);", region=R_RINCR),
    Edit([122], ARITH_R, "F-ARITH", CONV, "zttRoundIncrement RDN behaves as RUP", CONF,
         "return negative && fractional != 0.0L;",
         "return ZTTM(122, negative && fractional != 0.0L, !negative && fractional != 0.0L);", region=R_RINCR),
    Edit([125], CONST, "F-CONST", CONV, "zttRoundIncrement RNO rounds up on every inexact value", CONF,
         "return fractional != 0.0L && !(integral & 1);",
         "return ZTTM(125, fractional != 0.0L && !(integral & 1), fractional != 0.0L);", region=R_RINCR),
    # ---------------- shared: datatype descriptor ----------------
    Edit([131], CAST, "F-CAST", ALL, "float descriptor: rounding mode ignored (RNE)", CONF,
         "info.rounding = static_cast<ZttRoundingMode>(rounding);",
         "info.rounding = ZTTM(131, static_cast<ZttRoundingMode>(rounding), ZttRoundingMode::Rne);", region=R_DECODE),
    Edit([132], CAST, "F-CAST", ALL, "integer descriptor: rounding mode ignored (RNU)", CONF,
         "info.integerRounding = static_cast<ZttIntegerRoundingMode>( (value & ZttIntegerRoundingMask) >> 27);",
         "info.integerRounding = ZTTM(132, static_cast<ZttIntegerRoundingMode>((value & ZttIntegerRoundingMask) >> 27), ZttIntegerRoundingMode::Rnu);", region=R_DECODE),
    Edit([133], CAST, "F-CAST", ALL, "integer descriptor: saturation bit ignored", CONF,
         "info.saturating = value & ZttIntegerSaturationBit;",
         "info.saturating = ZTTM(133, value & ZttIntegerSaturationBit, 0);", region=R_DECODE),
    Edit([134], CAST, "F-CAST", ALL, "integer descriptor: signedness flipped", CONF,
         "info.isSigned = value & ZttIntegerSignBit;",
         "info.isSigned = ZTTM(134, value & ZttIntegerSignBit, !(value & ZttIntegerSignBit));", region=R_DECODE),
    Edit([135], TUPLE, "F-TUPLE", ALL, "float descriptor: reserved bits accepted", CONF,
         "if ((value & ZttFpReservedMask) != 0 ||", "if (ZTTM(135, (value & ZttFpReservedMask) != 0, false) ||", region=R_DECODE),
    Edit([136], TUPLE, "F-TUPLE", ALL, "float descriptor: reserved rounding codes accepted", CONF,
         "rounding > static_cast<uint32_t>(ZttRoundingMode::Rno) ||",
         "ZTTM(136, rounding > static_cast<uint32_t>(ZttRoundingMode::Rno), false) ||", region=R_DECODE),
    Edit([137], TUPLE, "F-TUPLE", ALL, "integer descriptor: reserved bits accepted", CONF,
         "if ((value & ZttIntegerReservedMask) != 0 ||", "if (ZTTM(137, (value & ZttIntegerReservedMask) != 0, false) ||", region=R_DECODE),
    # ---------------- shared: pack factor / group size / register span ----------------
    Edit([141], SCALE, "F-SCALE", WIDE, "packed operand counted as half the squares (only the first half converted/moved)", CONF,
         "factor = unitBits / type.bits;",
         "factor = ZTTM(141, unitBits / type.bits, unitBits / type.bits > 1 ? unitBits / type.bits / 2 : 1);", region=R_PACK),
    Edit([146], LAUNCH, "F-LAUNCH", WIDE, "physical M-register size computed as len * UDS instead of len * len * UDS (elements of a wide or packed operand looked up in the wrong register)", CONF,
         "return uint64_t(len) * len * xc->readMiscReg(MISCREG_AMEUDSZ);",
         "return ZTTM(146, uint64_t(len) * len, uint64_t(len)) * xc->readMiscReg(MISCREG_AMEUDSZ);", region=R_PHYS),
    Edit([142], LAUNCH, "F-LAUNCH", WIDE, "wide datatype: register group size off by one (neighbour register written)", CONF,
         "groupSize = type.bits / unitBits;", "groupSize = ZTTM(142, type.bits / unitBits, type.bits / unitBits + 1);", region=R_GROUP),
    Edit([144], LAUNCH, "F-LAUNCH", WIDE, "wide operand: only the first register of each group used", CONF,
         "squareCount * groupSize;", "squareCount * ZTTM(144, groupSize, 1);", region=R_SPAN),
    Edit([143], BOUND, "F-BOUND", WIDE, "register group alignment check removed", CONF,
         "return span && base % groupSize == 0 &&", "return span && ZTTM(143, base % groupSize == 0, true) &&", region=R_SPAN),
    Edit([145], BOUND, "F-BOUND", WIDE, "register span bound off by one (operand ending at the last register rejected)", CONF,
         "base + span <= RiscvISA::NumZttMatRegs;",
         "(ZTTM(145, base + span <= RiscvISA::NumZttMatRegs, base + span < RiscvISA::NumZttMatRegs));", region=R_SPAN),
    # ---------------- shared: unsupported report / commit / layout ----------------
    Edit([151], SYNC, "F-ORDER", ALL, "amestatus.UN never reported (unsupported tuple silently accepted)", CONF,
         "xc->setMiscReg(MISCREG_AMESTATUS, xc->readMiscReg(MISCREG_AMESTATUS) | 0x1);",
         "if (!ZTTM(151, false, true)) xc->setMiscReg(MISCREG_AMESTATUS, xc->readMiscReg(MISCREG_AMESTATUS) | 0x1);", region=R_UN),
    Edit([152, 153], LAUNCH, "F-LAUNCH / F-IDX", COMMIT, {152: "commit writes the base register only", 153: "commit writes registers shifted down by one"}, CONF,
         "for (uint32_t i = 1; i < span; ++i) { xc->tcBase()->setReg( RiscvISA::matRegClass[RiscvISA::ZttMatRegBase + base + i],",
         "for (uint32_t i = 1; i < ZTTM(152, span, 1); ++i) { xc->tcBase()->setReg(RiscvISA::matRegClass[RiscvISA::ZttMatRegBase + base + ZTTM(153, i, i - 1)],", region=R_COMMIT),
    Edit([161, 165], LAYOUT, "F-LAYOUT", RD_LAYOUT, {161: "M-operand element read: bit order reversed", 165: "M-operand element read: halves of a wide element swapped"}, CONF,
         "const uint64_t linearBit = operandBit + bit;",
         "const uint64_t linearBit = operandBit + ZTTM(161, ZTTM(165, bit, type.bits > 32 ? (bit ^ 32u) : bit), type.bits - 1 - bit);", region=R_READ),
    Edit([161, 165], LAYOUT, "F-LAYOUT", WR_LAYOUT, {161: "M-operand element write: bit order reversed", 165: "M-operand element write: halves of a wide element swapped"}, CONF,
         "const uint64_t linearBit = operandBit + bit;",
         "const uint64_t linearBit = operandBit + ZTTM(161, ZTTM(165, bit, type.bits > 32 ? (bit ^ 32u) : bit), type.bits - 1 - bit);", region=R_WRITE),
    Edit([164], IDX, "F-IDX", ["mpack.ew.x", "munpack.ew.x"], "packed slot addressed as slot ^ 1 (read side)", CONF,
         "(uint64_t(square) * len * len + uint64_t(row) * len + column) *",
         "(uint64_t(ZTTM(164, square, square ^ 1u)) * len * len + uint64_t(row) * len + column) *", region=R_TILESQ),
    Edit([164], IDX, "F-IDX", ["mpack.ew.x", "munpack.ew.x"], "packed slot addressed as slot ^ 1 (write side)", CONF,
         "(uint64_t(square) * len * len + uint64_t(row) * len + column) *",
         "(uint64_t(ZTTM(164, square, square ^ 1u)) * len * len + uint64_t(row) * len + column) *", region=R_WRITESQ),
    Edit([162], IDX, "F-IDX", ["mpack.ew.x"] + BCAST, "M-operand square extracted transposed", CONF,
         "(uint64_t(square) * len + row) * len + col;",
         "(uint64_t(square) * len + ZTTM(162, row, col)) * len + ZTTM(162, col, row);", region=R_EXTRACT),
    Edit([163], IDX, "F-IDX", BCAST, "result square inserted transposed", CONF,
         "(uint64_t(square) * len + row) * len + col;",
         "(uint64_t(square) * len + ZTTM(163, row, col)) * len + ZTTM(163, col, row);", region=R_INSERT),
    # ---------------- mpack.ew.x ----------------
    Edit([410, 411, 412], {410: CONST, 411: BOUND, 412: LAUNCH}, "F-CONST / F-BOUND / F-LAUNCH", ["mpack.ew.x"],
         {410: "slot index off by one", 411: "slot index not masked (out-of-range slot: write silently dropped)",
          412: "whole destination register cleared before the slot is written"}, DEC,
         SLOT, SLOTM % (411, 410) + "\n                if (ZTTM(412, false, true)) zttDestReg.zero();", region=R_MPACK),
    Edit([413], CAST, "F-CAST", ["mpack.ew.x"], "no conversion (raw element bits copied into the slot)", DEC,
         "zttWriteTileSquareElement(zttDestReg, destType, len, slot, row, col, zttConvertElement( raw, srcType, destType, xc, zttFpEnv));",
         "zttWriteTileSquareElement(zttDestReg, destType, len, slot, row, col, ZTTM(413, zttConvertElement(raw, srcType, destType, xc, zttFpEnv), raw));", region=R_MPACK),
    Edit([414], TUPLE, "F-TUPLE", ["mpack.ew.x"], "non-packed destination datatype accepted", DEC,
         "!zttPackFactor(xc, destType, factor) || factor <= 1 ||", "!zttPackFactor(xc, destType, factor) || ZTTM(414, factor <= 1, false) ||", region=R_MPACK),
    Edit([415], TUPLE, "F-TUPLE", ["mpack.ew.x"], "packed source datatype accepted", DEC,
         "srcType.bits < xc->readMiscReg(MISCREG_AMEUDSZ) ||", "ZTTM(415, srcType.bits < xc->readMiscReg(MISCREG_AMEUDSZ), false) ||", region=R_MPACK),
    Edit([416, 417], {416: TUPLE, 417: ORDER}, "F-TUPLE / F-ORDER", ["mpack.ew.x"],
         {416: "float<->int packing accepted", 417: "unsupported tuple raises Illegal Instruction instead of setting UN"}, DEC,
         UNSUPPORTED, UNSUPPORTEDM % (416, 417), region=R_MPACK),
    # ---------------- munpack.ew.x ----------------
    Edit([420, 421], {420: CONST, 421: BOUND}, "F-CONST / F-BOUND", ["munpack.ew.x"],
         {420: "slot index off by one", 421: "slot index not masked (out-of-range slot: reads zeros)"}, DEC,
         SLOT, SLOTM % (421, 420), region=R_MUNPACK),
    Edit([422], CAST, "F-CAST", ["munpack.ew.x"], "no conversion (raw element bits copied)", DEC,
         "zttWriteMOperandElement( result, physicalBits, destType, element, zttConvertElement( raw, srcType, destType, xc, zttFpEnv));",
         "zttWriteMOperandElement(result, physicalBits, destType, element, ZTTM(422, zttConvertElement(raw, srcType, destType, xc, zttFpEnv), raw));", region=R_MUNPACK),
    Edit([423], TUPLE, "F-TUPLE", ["munpack.ew.x"], "non-packed source datatype accepted", DEC,
         "!zttPackFactor(xc, srcType, factor) || factor <= 1 ||", "!zttPackFactor(xc, srcType, factor) || ZTTM(423, factor <= 1, false) ||", region=R_MUNPACK),
    Edit([424], TUPLE, "F-TUPLE", ["munpack.ew.x"], "packed destination datatype accepted", DEC,
         "destType.bits < xc->readMiscReg(MISCREG_AMEUDSZ) ||", "ZTTM(424, destType.bits < xc->readMiscReg(MISCREG_AMEUDSZ), false) ||", region=R_MUNPACK),
    Edit([425, 426], {425: TUPLE, 426: ORDER}, "F-TUPLE / F-ORDER", ["munpack.ew.x"],
         {425: "float<->int unpacking accepted", 426: "unsupported tuple raises Illegal Instruction instead of setting UN"}, DEC,
         UNSUPPORTED, UNSUPPORTEDM % (425, 426), region=R_MUNPACK),
    # ---------------- mconv.ew ----------------
    Edit([460], IDX, "F-IDX", ["mconv.ew"], "source read from the destination register instead of ms1", DEC,
         "sources[0] = zttSrcReg;", "sources[0] = ZTTM(460, zttSrcReg, zttDestReg);", region=R_MCONV),
    Edit([461], LAUNCH, "F-LAUNCH", ["mconv.ew"], "only the first square of each register converted", DEC,
         "uint64_t(squareCount) * len * len;", "ZTTM(461, uint64_t(squareCount) * len * len, uint64_t(len) * len);", region=R_MCONV),
    Edit([462], IDX, "F-IDX", ["mconv.ew"], "source element index transposed within its 4x4 square", DEC,
         "sources, physicalBits, srcType, element);",
         "sources, physicalBits, srcType, ZTTM(462, element, (element >> 4) * 16 + (element & 3u) * 4 + ((element >> 2) & 3u)));", region=R_MCONV),
    Edit([463], IDX, "F-IDX", ["mconv.ew"], "destination element index transposed within its 4x4 square", DEC,
         "results, physicalBits, destType, element,",
         "results, physicalBits, destType, ZTTM(463, element, (element >> 4) * 16 + (element & 3u) * 4 + ((element >> 2) & 3u)),", region=R_MCONV),
    Edit([464], LAUNCH, "F-LAUNCH", ["mconv.ew"], "only the base destination register written", DEC,
         "for (uint32_t i = 1; i < destSpan; ++i)", "for (uint32_t i = 1; i < ZTTM(464, destSpan, 1); ++i)", region=R_MCONV),
    # ---------------- mmov.m.a / mmov.a.m / mmov.m.m ----------------
    Edit([433], TUPLE, "F-TUPLE", ["mmov.m.a"], "datatype mismatch accepted", DEC, MISMATCH, MISMATCHM % 433, region=R_MMOV_MA),
    Edit([434], TUPLE, "F-TUPLE", ["mmov.m.a"], "pack_factor > 4 accumulators no longer unsupported", DEC, PACKED_GATE, PACKED_GATEM % 434, region=R_MMOV_MA),
    Edit([432], RELOP, "F-RELOP", ["mmov.m.a"], "accumulator span check off by one (exact fit rejected)", DEC,
         "if (ZTT_AMOV_AS + packFactor > RiscvISA::NumZttAccRegs)",
         "if (ZTT_AMOV_AS + packFactor > ZTTM(432, RiscvISA::NumZttAccRegs, RiscvISA::NumZttAccRegs - 1))", region=R_MMOV_MA),
    Edit([431], LAUNCH, "F-LAUNCH", ["mmov.m.a"], "only the first accumulator moved", DEC,
         "for (uint32_t square = 0; square < packFactor;", "for (uint32_t square = 0; square < ZTTM(431, packFactor, 1);", region=R_MMOV_MA),
    Edit([430], IDX, "F-IDX", ["mmov.m.a"], "accumulators packed in reverse order", DEC,
         "sources[square], type, len, row, col);",
         "sources[ZTTM(430, square, packFactor - 1 - square)], type, len, row, col);", region=R_MMOV_MA),
    Edit([437], TUPLE, "F-TUPLE", ["mmov.a.m"], "datatype mismatch accepted", DEC, MISMATCH, MISMATCHM % 437, region=R_MMOV_AM),
    Edit([438], TUPLE, "F-TUPLE", ["mmov.a.m"], "pack_factor > 4 accumulators no longer unsupported", DEC, PACKED_GATE, PACKED_GATEM % 438, region=R_MMOV_AM),
    Edit([436], LAUNCH, "F-LAUNCH", ["mmov.a.m"], "only the first square moved", DEC,
         "for (uint32_t square = 0; square < packFactor;", "for (uint32_t square = 0; square < ZTTM(436, packFactor, 1);", region=R_MMOV_AM),
    Edit([439], IDX, "F-IDX", ["mmov.a.m"], "squares written to the accumulators in reverse order", DEC,
         "zttWriteTileElement(results[square], type,", "zttWriteTileElement(results[ZTTM(439, square, packFactor - 1 - square)], type,", region=R_MMOV_AM),
    Edit([440], TUPLE, "F-TUPLE", ["mmov.m.m"], "datatype mismatch accepted", DEC, MISMATCH, MISMATCHM % 440, region=R_MMOV_MM),
    Edit([441], LAUNCH, "F-LAUNCH", ["mmov.m.m"], "only the base register copied", DEC,
         "for (uint32_t i = 1; i < destSpan; ++i) xc->tcBase()->setReg(",
         "for (uint32_t i = 1; i < ZTTM(441, destSpan, 1); ++i) xc->tcBase()->setReg(", region=R_MMOV_MM),
    Edit([442], IDX, "F-IDX", ["mmov.m.m"], "every extra destination register copies the base register", DEC,
         "&source[i]);", "&source[ZTTM(442, i, 0)]);", count=2, pick=[1], region=R_MMOV_MM),
    # ---------------- mfrint family ----------------
    Edit([484], ARITH_R, "F-ARITH", ["mfrintn.ew"], "mfrintn rounds toward -infinity instead of to nearest", ARITH,
         "ZttRoundingMode rounding = ZttRoundingMode::Rne;", "ZttRoundingMode rounding = ZTTM(484, ZttRoundingMode::Rne, ZttRoundingMode::Rdn);", region=R_FRINT),
    Edit([481], ARITH_R, "F-ARITH", ["mfrintm.ew"], "mfrintm rounds up instead of down", ARITH,
         "rounding = ZttRoundingMode::Rdn;", "rounding = ZTTM(481, ZttRoundingMode::Rdn, ZttRoundingMode::Rup);", region=R_FRINT),
    Edit([482], ARITH_R, "F-ARITH", ["mfrintp.ew"], "mfrintp rounds down instead of up", ARITH,
         "rounding = ZttRoundingMode::Rup;", "rounding = ZTTM(482, ZttRoundingMode::Rup, ZttRoundingMode::Rdn);", region=R_FRINT),
    Edit([483], ARITH_R, "F-ARITH", ["mfrintz.ew"], "mfrintz rounds to nearest instead of toward zero", ARITH,
         "rounding = ZttRoundingMode::Rtz;", "rounding = ZTTM(483, ZttRoundingMode::Rtz, ZttRoundingMode::Rne);", region=R_FRINT),
    Edit([485], STAB, "F-STAB", FRINT, "no rounding to integral (input passed through)", ARITH,
         "const auto integral = zttSoftFloatRoundToInt(a, lhsType, rounding, fpEnv);",
         "const auto integral = ZTTM(485, zttSoftFloatRoundToInt(a, lhsType, rounding, fpEnv), a);", region=R_FRINT),
    Edit([486], ARITH_R, "F-ARITH", ["mfrintm.ew"], "host long double path: floor replaced by ceil", ARITH,
         "case ZttElemwiseOp::FrintM: value = std::floor(av); break;",
         "case ZttElemwiseOp::FrintM: value = ZTTM(486, std::floor(av), std::ceil(av)); break;"),
    Edit([487], ARITH_R, "F-ARITH", ["mfrintn.ew"], "host long double path: nearbyint replaced by floor", ARITH,
         "case ZttElemwiseOp::FrintN: value = std::nearbyint(av); break;",
         "case ZttElemwiseOp::FrintN: value = ZTTM(487, std::nearbyint(av), std::floor(av)); break;"),
    Edit([488], ARITH_R, "F-ARITH", ["mfrintp.ew"], "host long double path: ceil replaced by floor", ARITH,
         "case ZttElemwiseOp::FrintP: value = std::ceil(av); break;",
         "case ZttElemwiseOp::FrintP: value = ZTTM(488, std::ceil(av), std::floor(av)); break;"),
    Edit([489], ARITH_R, "F-ARITH", ["mfrintz.ew"], "host long double path: trunc replaced by floor", ARITH,
         "case ZttElemwiseOp::FrintZ: value = std::trunc(av); break;",
         "case ZttElemwiseOp::FrintZ: value = ZTTM(489, std::trunc(av), std::floor(av)); break;"),
    # ---------------- mcolbcast / mrowbcast ----------------
    Edit([500, 501, 502, 503], {500: IDX, 501: BCAST_OP, 502: IDX, 503: BCAST_OP}, "F-IDX / F-BCAST",
         {500: ["mcolbcast.ew.x"], 501: ["mcolbcast.ew.x"], 502: ["mrowbcast.ew.x"], 503: ["mrowbcast.ew.x"]},
         {500: "column index off by one", 501: "plain copy instead of a column broadcast",
          502: "row index off by one", 503: "plain copy instead of a row broadcast"}, ARITH,
         "const uint32_t srcRow = %s ? row : index; const uint32_t srcCol = %s ? index : col;",
         "const uint32_t srcRow = %s ? row : ZTTM(503, ZTTM(502, index, (index + 1u) %% len), row);\n"
         "                    const uint32_t srcCol = %s ? ZTTM(501, ZTTM(500, index, (index + 1u) %% len), col) : col;", region=R_AXIS),
    Edit([504], RELOP, "F-RELOP", BCAST, "index == N accepted instead of raising Illegal Instruction", ARITH,
         "if (index >= len)", "if (ZTTM(504, index >= len, index > len))", region=R_AXIS),
    Edit([505], BOUND, "F-BOUND", BCAST, "index reduced to its low two bits (out-of-range index never detected)", ARITH,
         "const uint32_t index = static_cast<uint32_t>(zttScalar);",
         "const uint32_t index = ZTTM(505, static_cast<uint32_t>(zttScalar), static_cast<uint32_t>(zttScalar & 3u));", region=R_AXIS),
    Edit([506], TUPLE, "F-TUPLE", BCAST, "packed datatypes accepted", ARITH,
         "if (destPack != 1 || srcPack != 1) {", "if (ZTTM(506, destPack != 1 || srcPack != 1, false)) {", region=R_AXIS),
    Edit([507], TUPLE, "F-TUPLE", BCAST, "descriptor mismatch accepted", ARITH,
         "if (zttDestType != zttSrcType) {", "if (ZTTM(507, zttDestType != zttSrcType, false)) {", region=R_AXIS),
    # ---------------- mmove{8,16,32,64}.m.x ----------------
    Edit(list(range(520, 528)), sub(TO_SPEC[0], range(520, 528)), sub(TO_SPEC[1], range(520, 528)),
         sub(TO_SPEC[2], range(520, 528)), sub(TO_SPEC[3], range(520, 528)), MV,
         POS_TO, POS_TO_M, region=R_TOM),
    Edit(list(range(528, 536)), sub(TO_SPEC[0], range(528, 536)), sub(TO_SPEC[1], range(528, 536)),
         sub(TO_SPEC[2], range(528, 536)), sub(TO_SPEC[3], range(528, 536)), MV,
         LOOP_TO, LOOP_M + "uint8_t &byte = bytes[row][offset / 8];", region=R_TOM),
    # ---------------- mmove{8,16,32,64}.x.m ----------------
    Edit(list(range(540, 548)), sub(FROM_SPEC[0], range(540, 548)), sub(FROM_SPEC[1], range(540, 548)),
         sub(FROM_SPEC[2], range(540, 548)), sub(FROM_SPEC[3], range(540, 548)), MV,
         POS_FROM, POS_FROM_M, region=R_FROM),
    Edit(list(range(548, 556)), sub(FROM_SPEC[0], range(548, 556)), sub(FROM_SPEC[1], range(548, 556)),
         sub(FROM_SPEC[2], range(548, 556)), sub(FROM_SPEC[3], range(548, 556)), MV,
         LOOP_FROM, LOOP_M + "const uint8_t byte = bytes[row][offset / 8];", region=R_FROM),
    Edit([556, 557, 558], SIGN_SPEC[0], SIGN_SPEC[1], SIGN_SPEC[2], SIGN_SPEC[3], MV,
         "zttResult = result;",
         "zttResult = ZTTM(%d, result, (elemBits >= 64 || !(result & (RegVal(1) << (elemBits - 1)))) ? result : (result | ~((RegVal(1) << elemBits) - 1)));",
         region=R_FROM),
]

# infrastructure: mutant selector + ZTTM macro (no mutant id; id 0 is reserved and never listed)
INFRA_INCLUDE = Edit([], "infra", "-", [], "<cstdlib> and <type_traits> for the switch", CONF,
                     "#include <array>", "#include <array>\n#include <cstdlib>\n#include <type_traits>")
INFRA = Edit([], "infra", "-", [], "ZTTM switch infrastructure", CONF,
             "enum class ZttElemType {",
             "// Controlled-mutation switch (ztt-ame-test/mutants): ZTT_MUTANT=<id> selects one mutant.\n"
             "const int zttMutantId = []() { const char *e = std::getenv(\"ZTT_MUTANT\"); return e ? std::atoi(e) : -1; }();\n"
             "// The mutated branch is converted to the type of the original branch, so any pair of\n"
             "// replacement expressions is a valid conditional (boost multiprecision expressions, Fault, void).\n"
             "#define ZTTM(id, normal, mutated) ((zttMutantId == (id)) ? static_cast<std::decay_t<decltype(normal)>>(mutated) : (normal))\n\n"
             "enum class ZttElemType {")
TEMPLATE_ARGS = [
    Edit([], "infra", "-", [], "template arguments of the to-M mutants", MV, "''' % width", TO_ARGS, region=R_TOM),
    Edit([], "infra", "-", [], "template arguments of the from-M mutants", MV, "''' % width", FROM_ARGS, region=R_FROM),
]


def expand(edit: Edit) -> list[dict]:
    """One manifest record per mutant id."""
    return [{"id": i, "operator": per(edit.op, i), "fault_class": per(edit.fault, i),
             "scope": per(edit.scope, i), "what": per(edit.what, i), "file": edit.file}
            for i in edit.ids]


def apply(root: Path, check: bool) -> int:
    texts: dict[str, str] = {}
    problems = 0
    for edit in [INFRA_INCLUDE, INFRA] + EDITS + TEMPLATE_ARGS:
        path = root / edit.file
        if edit.file not in texts:
            texts[edit.file] = path.read_text(encoding="utf-8")
        text = texts[edit.file]
        if edit.region:
            s = re.search(flex(edit.region[0]), text)
            e = re.search(flex(edit.region[1]), text[s.end():]) if s else None
            if not s or not e:
                print(f"REGION NOT FOUND {edit.ids} {edit.file}: {edit.region}")
                problems += 1
                continue
            lo, hi = s.start(), s.end() + e.start()
        else:
            lo, hi = 0, len(text)
        matches = list(re.finditer(flex(edit.anchor), text[lo:hi]))
        if len(matches) != edit.count:
            print(f"ANCHOR MISMATCH {edit.ids} {edit.file}: expected {edit.count}, found {len(matches)}: {edit.anchor[:70]}")
            problems += 1
            continue
        for r in (edit.repl.values() if isinstance(edit.repl, dict) else [edit.repl]):
            if balance(r) != balance(edit.anchor):    # a replacement must open and close what the anchor did
                print(f"UNBALANCED REPLACEMENT {edit.ids} {edit.file}: anchor {balance(edit.anchor)}, replacement {balance(r)}")
                problems += 1
        if isinstance(edit.repl, dict):          # one replacement per match index
            for idx in sorted(edit.repl, reverse=True):
                m = matches[idx]
                text = text[:lo + m.start()] + edit.repl[idx] + text[lo + m.end():]
        else:
            if edit.pick and max(edit.pick) >= len(matches):
                print(f"PICK OUT OF RANGE {edit.ids} {edit.file}: {edit.pick} of {len(matches)}")
                problems += 1
                continue
            chosen = [matches[i] for i in edit.pick] if edit.pick else matches
            for m in reversed(chosen):             # right to left keeps earlier offsets valid
                text = text[:lo + m.start()] + edit.repl + text[lo + m.end():]
        texts[edit.file] = text
    manifest: dict[int, dict] = {}
    for e in EDITS:                              # multi-site mutants (read + write side) are merged
        for r in expand(e):
            if r["id"] in manifest:
                manifest[r["id"]]["scope"] = sorted(set(manifest[r["id"]]["scope"]) | set(r["scope"]))
                manifest[r["id"]]["what"] += " / " + r["what"].replace("M-operand element ", "")
            else:
                manifest[r["id"]] = r
    records = list(manifest.values())
    ids = [i for e in EDITS for i in e.ids]
    extra = {i for i in ids if ids.count(i) > 1} - MULTI_SITE
    if extra or min(ids) <= 0:
        print(f"duplicate or reserved mutant ids: {sorted(extra)}")
        problems += 1
    if problems:
        print(f"{problems} problem(s); nothing written")
        return 1
    if not check:
        for f, t in texts.items():
            (root / f).write_text(t, encoding="utf-8")
    print(f"{'OK (check only)' if check else 'applied'}: {len(EDITS)} edit sites, {len(records)} mutants, {len(texts)} files")
    if not check:
        out = Path(__file__).resolve().parent / "manifest.json"
        out.write_text(json.dumps({"selector": "ZTT_MUTANT=<id> (unset: unmodified behaviour)",
                                   "root": str(root), "files": sorted(texts), "mutants": records},
                                  indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", out)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    return apply(Path(a.root), a.check)


if __name__ == "__main__":
    sys.exit(main())
