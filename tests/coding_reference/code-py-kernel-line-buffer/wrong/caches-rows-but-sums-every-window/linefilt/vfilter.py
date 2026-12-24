# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The vertical box filter."""
from .ops import ListOps


def vbox(source, taps, ops=None):
    """Yield the output rows of a `taps`-row vertical box filter over `source`, top to bottom."""
    if taps < 1 or taps % 2 == 0:
        raise ValueError("taps must be odd and at least 1")
    if ops is None:
        ops = ListOps()
    radius = taps // 2
    height = source.height
    cache = {}

    def row_at(index):
        while len(cache) <= index:
            cache[len(cache)] = source.read_row(len(cache))
        return cache[index]

    for y in range(height):
        acc = ops.zeros(source.width)
        for k in range(-radius, radius + 1):
            ops.add(acc, row_at(min(max(y + k, 0), height - 1)))
        yield ops.mean(acc, taps)
