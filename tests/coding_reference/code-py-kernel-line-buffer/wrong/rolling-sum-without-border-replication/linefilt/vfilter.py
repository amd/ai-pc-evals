# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The vertical box filter."""
from collections import deque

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
    window = deque()
    acc = ops.zeros(source.width)
    read = 0
    oldest = 0
    for y in range(height):
        # Bring in the rows this window needs; a window at the border just holds fewer rows.
        while read <= min(y + radius, height - 1):
            row = source.read_row(read)
            read += 1
            window.append(row)
            ops.add(acc, row)
        while oldest < y - radius:
            ops.sub(acc, window.popleft())
            oldest += 1
        yield ops.mean(acc, taps)
