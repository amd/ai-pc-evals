# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Turning a real-valued scale into the whole numbers the kernels use."""
from fractions import Fraction

MAX_SHIFT = 31
ONE_Q31 = 2**31


def quantize_multiplier(scale):
    """`(multiplier, shift)` such that `multiplier / 2**31 / 2**shift` is as close to `scale` as it gets.

    `scale` is a Fraction with `0 < scale < 1`. The multiplier is normalised: it is at
    least `2**30`, so it keeps 31 significant bits. Raises ValueError when the scale is
    out of range or too small for a shift of at most 31.
    """
    scale = Fraction(scale)
    if not 0 < scale < 1:
        raise ValueError("scale must be between 0 and 1")
    shift = 0
    while scale < Fraction(1, 2):
        scale *= 2
        shift += 1
    multiplier = (scale * ONE_Q31 + Fraction(1, 2)).__floor__()
    if multiplier == ONE_Q31:
        if shift == 0:
            multiplier = ONE_Q31 - 1
        else:
            multiplier = ONE_Q31 // 2
            shift -= 1
    if shift > MAX_SHIFT:
        raise ValueError("scale is too small")
    return multiplier, shift
