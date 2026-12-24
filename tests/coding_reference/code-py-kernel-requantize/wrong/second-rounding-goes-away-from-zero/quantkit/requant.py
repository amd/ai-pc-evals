# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Requantization: scaling a 32-bit accumulator down to an int8 output.

The README spells out the arithmetic step by step.
"""
from .sat import INT8_MAX, INT8_MIN, in_int32, saturate_int8

MAX_MULTIPLIER = 2**31 - 1
MAX_SHIFT = 31


def _check_params(multiplier, shift, zero_point):
    if not 0 <= multiplier <= MAX_MULTIPLIER:
        raise ValueError("multiplier must be in 0 .. 2**31 - 1")
    if not 0 <= shift <= MAX_SHIFT:
        raise ValueError("shift must be in 0 .. 31")
    if not INT8_MIN <= zero_point <= INT8_MAX:
        raise ValueError("zero_point must fit int8")


def _scale(acc, multiplier, shift, zero_point):
    if not in_int32(acc):
        raise ValueError("acc must fit 32 bits")
    prod = acc * multiplier
    magnitude = (abs(prod) + (1 << 30)) >> 31
    high = magnitude if prod >= 0 else -magnitude
    rounded = (abs(high) + ((1 << shift) >> 1)) >> shift
    scaled = rounded if high >= 0 else -rounded
    return saturate_int8(scaled + zero_point)


def requantize(acc, multiplier, shift, zero_point):
    """One accumulator to one int8 value. See the README for the exact steps."""
    _check_params(multiplier, shift, zero_point)
    return _scale(acc, multiplier, shift, zero_point)


def requantize_line(accs, multiplier, shift, zero_point):
    """A line of accumulators to a new list of int8 values. See the README."""
    _check_params(multiplier, shift, zero_point)
    return [_scale(acc, multiplier, shift, zero_point) for acc in accs]
