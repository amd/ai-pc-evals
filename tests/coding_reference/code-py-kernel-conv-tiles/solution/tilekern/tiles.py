# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""How the columns of an image are split across compute tiles."""
from dataclasses import dataclass

#: Columns a tile needs from each neighbour: one for a 3x3 kernel.
HALO = 1


@dataclass(frozen=True)
class Tile:
    """One column tile: its position in the plan (0 is the leftmost), its first column and how many it owns."""
    index: int
    width: int
    start: int = 0


def plan_tiles(width, tiles):
    """Split `width` columns into at most `tiles` tiles whose widths differ by at most one."""
    if width < 1 or tiles < 1:
        raise ValueError("width and tiles must be at least 1")
    count = min(tiles, width)
    base, extra = divmod(width, count)
    return [Tile(index=i, width=base + (1 if i < extra else 0), start=i * base + min(i, extra))
            for i in range(count)]
