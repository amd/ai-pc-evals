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
    if height < 1:
        return
    rows = [source.read_row(y) for y in range(height)]

    def row_at(index):
        return rows[min(max(index, 0), height - 1)]

    acc = ops.zeros(source.width)
    for k in range(-radius, radius + 1):
        ops.add(acc, row_at(k))
    yield ops.mean(acc, taps)
    for y in range(1, height):
        ops.add(acc, row_at(y + radius))
        ops.sub(acc, row_at(y - radius - 1))
        yield ops.mean(acc, taps)
