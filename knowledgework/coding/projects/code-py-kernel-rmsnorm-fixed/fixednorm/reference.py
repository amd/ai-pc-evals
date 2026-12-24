# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The floating-point RMSNorm the model was trained with. For tolerance checks only: the device has no floats."""
import math


def rmsnorm_float(row, gain):
    """`x * g / sqrt(mean(x * x))` for each value, as floats in the output's units: not rounded, not saturated.

    `row` holds int16 values and `gain` Q4.12 values; the result is in Q4.12 units too, so `4096.0` is 1.0.
    A row of zeros gives zeros.
    """
    if len(row) == 0 or len(row) != len(gain):
        raise ValueError("row and gain must have the same length, at least 1")
    mean_square = sum(x * x for x in row) / len(row)
    if mean_square == 0:
        return [0.0] * len(row)
    root = math.sqrt(mean_square)
    return [x * g / root for x, g in zip(row, gain)]
