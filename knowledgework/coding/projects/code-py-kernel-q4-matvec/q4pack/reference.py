# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The reference matrix-vector product: unpack everything, then do the sums. Correct, slow and memory-hungry."""
from .fixed import round_shift, sat16, sat32
from .format import BLOCK, check_args, unpack_all


def matvec_ref(packed, rows, cols, x, shift):
    """`y = W x` as the README's "The arithmetic" defines it. Returns a new list of `rows` int16 values."""
    check_args(packed, rows, cols, x, shift)
    weights = unpack_all(packed, rows, cols)
    out = []
    for row in weights:
        acc = 0
        for start in range(0, cols, BLOCK):
            stop = min(start + BLOCK, cols)
            acc = sat32(acc + sum(row[c] * x[c] for c in range(start, stop)))
        out.append(sat16(round_shift(acc, shift)))
    return out
