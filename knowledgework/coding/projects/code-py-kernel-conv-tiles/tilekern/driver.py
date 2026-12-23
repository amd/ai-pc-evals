# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Runs the convolution tile by tile and stitches the result."""
from .conv import check_args, conv3x3_valid
from .tile_io import load_tile, store_tile
from .tiles import HALO, plan_tiles


def conv3x3_tiled(image, width, height, kernel, shift, tiles):
    """`conv3x3_ref`, computed one column tile at a time. Tiles are independent of each other."""
    check_args(image, width, height, kernel, shift)
    out = [0] * (width * height)
    for tile in plan_tiles(width, tiles):
        buf = load_tile(image, width, height, tile)
        data = conv3x3_valid(buf, tile.width + 2 * HALO, height, kernel, shift)
        store_tile(out, width, height, tile, data)
    return out
