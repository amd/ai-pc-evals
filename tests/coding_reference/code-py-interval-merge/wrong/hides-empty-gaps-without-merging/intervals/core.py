# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Closed integer intervals: (start, end) with start <= end, both ends included."""


def _check(intervals):
    for start, end in intervals:
        if start > end:
            raise ValueError(f"interval ({start}, {end}) ends before it starts")


def merge(intervals):
    """The fewest intervals covering the same integers, sorted by start."""
    _check(intervals)
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def total_length(intervals):
    """How many integers the intervals hold, each counted once."""
    return sum(end - start + 1 for start, end in merge(intervals))


def gaps(intervals):
    """The intervals between the merged ones, in order."""
    merged = merge(intervals)
    found = [(a_end + 1, b_start - 1) for (_, a_end), (b_start, _) in zip(merged, merged[1:])]
    return [(start, end) for start, end in found if start <= end]
