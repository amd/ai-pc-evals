# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Moving pixels between the full image and one tile's buffer."""
from .tiles import HALO


def load_tile(image, width, height, tile):
    """The tile's columns with a halo of HALO columns on each side, as a flat buffer.

    The buffer is `tile.width + 2 * HALO` columns wide. Halo columns come from the
    neighbouring tiles; beyond the edge of the image they are 0.
    """
    start = tile.index * tile.width
    stop = start + tile.width
    buf = []
    for y in range(height):
        row = y * width
        for col in range(start - HALO, start):
            buf.append(image[row + col] if col >= 0 else 0)
        buf.extend(image[row + start:row + stop])
        for col in range(stop, stop + HALO):
            buf.append(image[row + col] if col < width else 0)
    return buf


def store_tile(out, width, height, tile, data):
    """Write a tile's result (`tile.width` columns per row) into its columns of `out`."""
    start = tile.index * tile.width
    for y in range(height):
        row = y * width + start
        out[row:row + tile.width] = data[y * tile.width:(y + 1) * tile.width]
