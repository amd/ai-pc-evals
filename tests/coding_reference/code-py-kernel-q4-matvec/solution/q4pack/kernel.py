# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The streaming matrix-vector kernel: straight from the packed bytes, one block at a time.

For a block with scale `s` and offset `o`, the sum of `(s * code + o) * x` is `s * sum(code * x) + o * sum(x)`:
the kernel reduces the codes against `x` first and applies the header once per block, so it never holds a
dequantised weight, let alone the matrix.
"""
from .fixed import round_shift, sat16, sat32
from .format import BLOCK, HEADER_BYTES, PAYLOAD_BYTES, check_args


def _signed4(code):
    return code - 16 if code > 7 else code


def _signed8(byte):
    return byte - 256 if byte > 127 else byte


def matvec_q4(packed, rows, cols, x, shift):
    """`y = W x`, bit for bit what `matvec_ref` returns, reading `packed` as a stream (README, "The kernel")."""
    check_args(packed, rows, cols, x, shift)
    out = []
    pos = 0
    for _ in range(rows):
        acc = 0
        for start in range(0, cols, BLOCK):
            count = min(BLOCK, cols - start)
            scale = packed[pos]
            offset = _signed8(packed[pos + 1])
            pos += HEADER_BYTES
            code_sum = 0
            x_sum = 0
            for k in range(count // 2):
                byte = packed[pos + k]
                first, second = x[start + 2 * k], x[start + 2 * k + 1]
                code_sum += _signed4(byte & 0xF) * first + _signed4(byte >> 4) * second
                x_sum += first + second
            if count % 2:
                last = x[start + count - 1]
                code_sum += _signed4(packed[pos + count // 2] & 0xF) * last
                x_sum += last
            pos += PAYLOAD_BYTES
            acc = sat32(acc + scale * code_sum + offset * x_sum)
        out.append(sat16(round_shift(acc, shift)))
    return out
