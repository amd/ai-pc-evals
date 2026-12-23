# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The streaming matrix-vector kernel: straight from the packed bytes, one weight at a time."""
from .fixed import round_shift, sat16, sat32
from .format import BLOCK, BLOCK_BYTES, HEADER_BYTES, check_args


def _signed4(code):
    return code - 16 if code > 7 else code


def _signed8(byte):
    return byte - 256 if byte > 127 else byte


def _code(packed, payload, index):
    byte = packed[payload + index // 2]
    return _signed4(byte >> 4 if index % 2 else byte & 0xF)


def matvec_q4(packed, rows, cols, x, shift):
    """`y = W x`, bit for bit what `matvec_ref` returns."""
    check_args(packed, rows, cols, x, shift)
    out = []
    pos = 0
    for _ in range(rows):
        acc = 0
        for start in range(0, cols, BLOCK):
            count = min(BLOCK, cols - start)
            scale = packed[pos]
            offset = _signed8(packed[pos + 1])
            block = 0
            for index in range(count):
                block += (scale * _code(packed, pos + HEADER_BYTES, index) + offset) * x[start + index]
            pos += BLOCK_BYTES
            acc = sat32(acc + block)
        out.append(sat16(round_shift(acc, shift)))
    return out
