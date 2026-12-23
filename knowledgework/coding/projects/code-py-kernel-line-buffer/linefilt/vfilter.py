# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The vertical box filter."""
from .ops import ListOps


def vbox(source, taps, ops=None):
    """Yield the output rows of a `taps`-row vertical box filter over `source`, top to bottom.

    See the README for the border rule, the rounding and the streaming contract.
    """
    if taps < 1 or taps % 2 == 0:
        raise ValueError("taps must be odd and at least 1")
    if ops is None:
        ops = ListOps()
    radius = taps // 2
    height = source.height
    for y in range(height):
        acc = ops.zeros(source.width)
        for k in range(-radius, radius + 1):
            row = source.read_row(min(max(y + k, 0), height - 1))
            ops.add(acc, row)
        yield ops.mean(acc, taps)
