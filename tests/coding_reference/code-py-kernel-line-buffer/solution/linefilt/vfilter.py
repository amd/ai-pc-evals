# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The vertical box filter."""
from collections import deque

from .ops import ListOps


def vbox(source, taps, ops=None):
    """Yield the output rows of a `taps`-row vertical box filter over `source`, top to bottom.

    A rolling sum over a line buffer of `taps` rows: each new output row adds the row that
    enters the window and subtracts the one that leaves it. See the README for the border
    rule, the rounding and the streaming contract.
    """
    if taps < 1 or taps % 2 == 0:
        raise ValueError("taps must be odd and at least 1")
    if ops is None:
        ops = ListOps()
    radius = taps // 2
    height = source.height
    if height < 1:
        return
    last = height - 1
    newest = 0
    newest_row = source.read_row(0)

    # The window for row 0: row 0 stands in for the rows above the image.
    window = deque()
    acc = ops.zeros(source.width)
    for k in range(-radius, radius + 1):
        wanted = min(max(k, 0), last)
        if wanted > newest:
            newest_row = source.read_row(wanted)
            newest = wanted
        window.append(newest_row)
        ops.add(acc, newest_row)
    yield ops.mean(acc, taps)

    for y in range(1, height):
        wanted = min(y + radius, last)
        if wanted > newest:
            newest_row = source.read_row(wanted)
            newest = wanted
        window.append(newest_row)
        ops.add(acc, newest_row)
        ops.sub(acc, window.popleft())
        yield ops.mean(acc, taps)
