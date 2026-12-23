# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The Q4 block format: how a weight matrix is stored. The README's "The packed format" is the specification."""

BLOCK = 16                       # weights per block
HEADER_BYTES = 2                 # scale, then offset
PAYLOAD_BYTES = BLOCK // 2       # two 4-bit codes per byte
BLOCK_BYTES = HEADER_BYTES + PAYLOAD_BYTES
MAX_SHIFT = 31


def blocks_per_row(cols):
    """Blocks one row of `cols` weights takes; the last one may be partly padding."""
    return (cols + BLOCK - 1) // BLOCK


def row_bytes(cols):
    return blocks_per_row(cols) * BLOCK_BYTES


def packed_size(rows, cols):
    return rows * row_bytes(cols)


def pack(codes, scales, offsets):
    """Pack a matrix. `codes[r][c]` is the 4-bit code of weight (r, c), -8..7; `scales[r][b]` (0..255) and
    `offsets[r][b]` (-128..127) belong to block `b` of row `r`. Every row has the same length."""
    out = bytearray()
    cols = len(codes[0]) if codes else 0
    for r, row in enumerate(codes):
        if len(row) != cols:
            raise ValueError("every row must have the same number of codes")
        if len(scales[r]) != blocks_per_row(cols) or len(offsets[r]) != blocks_per_row(cols):
            raise ValueError("one scale and one offset per block")
        for b in range(blocks_per_row(cols)):
            scale, offset = scales[r][b], offsets[r][b]
            if not 0 <= scale <= 255 or not -128 <= offset <= 127:
                raise ValueError("scale must be 0..255 and offset -128..127")
            out.append(scale)
            out.append(offset & 0xFF)
            block = list(row[b * BLOCK:(b + 1) * BLOCK])
            if any(not -8 <= code <= 7 for code in block):
                raise ValueError("a code must be -8..7")
            block += [0] * (BLOCK - len(block))
            for k in range(PAYLOAD_BYTES):
                out.append((block[2 * k] & 0xF) | ((block[2 * k + 1] & 0xF) << 4))
    return bytes(out)


def unpack_all(packed, rows, cols):
    """The whole matrix as a list of rows of weights (`scale * code + offset`). Slow and big: for tools and tests."""
    matrix = []
    for r in range(rows):
        row = []
        for c in range(cols):
            base = r * row_bytes(cols) + (c // BLOCK) * BLOCK_BYTES
            scale = packed[base]
            offset = packed[base + 1]
            offset = offset - 256 if offset > 127 else offset
            byte = packed[base + HEADER_BYTES + (c % BLOCK) // 2]
            code = (byte >> 4) if c % 2 else (byte & 0xF)
            code = code - 16 if code > 7 else code
            row.append(scale * code + offset)
        matrix.append(row)
    return matrix


def check_args(packed, rows, cols, x, shift):
    """The checks every matvec makes before it reads a weight. Uses `len()` only."""
    if rows < 0 or cols < 1:
        raise ValueError("rows must be at least 0 and cols at least 1")
    if len(packed) != packed_size(rows, cols):
        raise ValueError(f"{rows} x {cols} weights take {packed_size(rows, cols)} bytes, not {len(packed)}")
    if len(x) != cols:
        raise ValueError(f"x must have {cols} values, not {len(x)}")
    if not 0 <= shift <= MAX_SHIFT:
        raise ValueError(f"shift must be 0..{MAX_SHIFT}")
