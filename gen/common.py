"""Helpers for writing harness case JSON files from logical values.

Every expectation produced through this module comes from the golden model in
``model/ztt.py`` (or from an explicit hand formula in the case script), never
from the simulator.

    from common import *
    tile([1.0, -2.5, 0], fp("fp16"), nregs=1)   # -> 16 hex words, packed fp16
    desc(fp("bf16"))                            # -> "0x20300110" (for "types")
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "model"))

import ztt  # noqa: E402
from ztt import (Dtype, convert, elements_to_words, fp, int_to_fp,  # noqa: E402,F401
                 integer, words_to_elements)

SENTINEL = 0xDEADBEEF          # old destination value: must not survive a correct write


def raw(value, dt: Dtype) -> int:
    """Python int or float -> raw element bits of datatype ``dt``.

    Integers are converted with the datatype's rounding (exact for small
    values).  A float must be exactly representable in ``dt`` unless you
    accept the datatype's rounding: 1.5 is exact in every type, 0.1 is not."""
    if dt.kind == "int":
        if not isinstance(value, int):
            raise TypeError(f"{dt} needs an int, got {value!r}")
        return value & ((1 << dt.bits) - 1)
    if isinstance(value, int):
        return int_to_fp(value, dt)[0]
    num, den = float(value).as_integer_ratio()        # value = num / 2**k
    return ztt.round_to_fp(num < 0, abs(num), -(den.bit_length() - 1), dt)[0]


def hexwords(words) -> list[str]:
    return [f"0x{int(w) & 0xFFFFFFFF:08x}" for w in words]


def tile(values, dt: Dtype, nregs: int = 1) -> list[str]:
    """``16 * nregs`` words holding ``nregs * dt.reg_elements`` logical values
    (element e sits at bits [e*bits, (e+1)*bits), Ztt 2.6)."""
    return hexwords(elements_to_words([raw(v, dt) for v in values], dt, nregs))


def untile(words, dt: Dtype, nregs: int = 1) -> list[int]:
    """Inverse of :func:`tile`: words (ints or "0x.." strings) -> raw elements."""
    return words_to_elements([int(w, 16) if isinstance(w, str) else int(w) for w in words],
                             dt, nregs)


def desc(dt: Dtype) -> str:
    """Datatype descriptor as the harness ``types`` entry."""
    return f"0x{dt.descriptor():08x}"


def sentinel(nregs: int = 1) -> list[str]:
    return [f"0x{SENTINEL:08x}"] * (16 * nregs)


def write_json(path, case: dict) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(case, indent=1) + "\n", encoding="utf-8")
    return path
