# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Fixed-point RMSNorm, one line at a time.

The README's "The fixed-point kernel" spells out the arithmetic step by step.
"""
from .qformat import INT16_MAX, INT16_MIN, sat16

NEWTON_STEPS = 3
MAX_MEAN_SQUARE = 1 << 30


def inv_sqrt_q15(m):
    """`(r, k)` with `r / 2**15` close to `2**(k/2) / sqrt(m)`. See the README."""
    if not 1 <= m <= MAX_MEAN_SQUARE:
        raise ValueError(f"the mean square must be 1..2**30, not {m}")
    bits = m.bit_length()
    k = bits + (bits & 1)
    v = m << (32 - k)
    y = (9 << 28) - ((5 * v) >> 4)
    for _ in range(NEWTON_STEPS):
        t = (y * y) >> 30
        u = (v * t) >> 32
        y = (y * ((3 << 30) - u)) >> 31
    return y >> 15, k


def _check_int16(values, what):
    for value in values:
        if not INT16_MIN <= value <= INT16_MAX:
            raise ValueError(f"{what} value {value} is not an int16")


def _norm(row, gain):
    mean_square = sum(x * x for x in row) // len(row)
    if mean_square == 0:
        return [0] * len(row)
    r, k = inv_sqrt_q15(mean_square)
    shift = 15 + k // 2
    half = 1 << (shift - 1)
    out = []
    for x, g in zip(row, gain):
        product = x * g * r
        magnitude = (abs(product) + half) >> shift
        out.append(sat16(-magnitude if product < 0 else magnitude))
    return out


def rmsnorm_row(row, gain):
    """One line to a new list of int16 values. See the README."""
    if len(row) == 0:
        raise ValueError("a row needs at least one value")
    if len(gain) != len(row):
        raise ValueError(f"{len(row)} values but {len(gain)} gains")
    _check_int16(row, "row")
    _check_int16(gain, "gain")
    return _norm(row, gain)


def rmsnorm_rows(source, gain):
    """A generator of output lines, one per line of `source`, each line read once and in order. See the README."""
    if source.width < 1:
        raise ValueError("the source must be at least one value wide")
    if len(gain) != source.width:
        raise ValueError(f"the source is {source.width} wide but there are {len(gain)} gains")
    _check_int16(gain, "gain")
    rows = [source.read_row(y) for y in range(source.height)]
    for y, row in enumerate(rows):
        if len(row) != source.width:
            raise ValueError(f"row {y} has {len(row)} values, not {source.width}")
        _check_int16(row, "row")
        yield _norm(row, gain)
