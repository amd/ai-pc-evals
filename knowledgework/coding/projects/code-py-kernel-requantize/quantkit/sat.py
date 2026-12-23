# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Integer ranges and saturation."""

INT8_MIN, INT8_MAX = -128, 127
INT32_MIN, INT32_MAX = -2**31, 2**31 - 1


def saturate_int8(value):
    """Clamp an integer to the int8 range."""
    if value < INT8_MIN:
        return INT8_MIN
    if value > INT8_MAX:
        return INT8_MAX
    return value


def in_int32(value):
    return INT32_MIN <= value <= INT32_MAX
