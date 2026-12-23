# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The matrix-vector kernel: decode the stream into weights, then do the sums."""
from .fixed import round_shift, sat16, sat32
from .format import BLOCK, HEADER_BYTES, PAYLOAD_BYTES, check_args


def _signed4(code):
    return code - 16 if code > 7 else code


def _signed8(byte):
    return byte - 256 if byte > 127 else byte


def _decode(packed, rows, cols):
    """Every weight, each packed byte read once."""
    matrix = []
    pos = 0
    for _ in range(rows):
        row = []
        for start in range(0, cols, BLOCK):
            scale = packed[pos]
            offset = _signed8(packed[pos + 1])
            pos += HEADER_BYTES
            codes = []
            for k in range(PAYLOAD_BYTES):
                byte = packed[pos + k]
                codes.append(_signed4(byte & 0xF))
                codes.append(_signed4(byte >> 4))
            pos += PAYLOAD_BYTES
            row.extend(scale * code + offset for code in codes[:min(BLOCK, cols - start)])
        matrix.append(row)
    return matrix


def matvec_q4(packed, rows, cols, x, shift):
    """`y = W x`, bit for bit what `matvec_ref` returns."""
    check_args(packed, rows, cols, x, shift)
    out = []
    for row in _decode(packed, rows, cols):
        acc = 0
        for start in range(0, cols, BLOCK):
            acc = sat32(acc + sum(row[c] * x[c] for c in range(start, min(start + BLOCK, cols))))
        out.append(sat16(round_shift(acc, shift)))
    return out
