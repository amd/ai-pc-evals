# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Fixed-point helpers shared by the reference and the kernel."""

INT16_MIN, INT16_MAX = -(1 << 15), (1 << 15) - 1
INT32_MIN, INT32_MAX = -(1 << 31), (1 << 31) - 1


def sat16(value):
    """Clamp to the int16 range."""
    return INT16_MIN if value < INT16_MIN else INT16_MAX if value > INT16_MAX else value


def sat32(value):
    """Clamp to the int32 range."""
    return INT32_MIN if value < INT32_MIN else INT32_MAX if value > INT32_MAX else value


def round_shift(value, shift):
    """`value / 2**shift` rounded to the nearest whole number, an exact half going up (toward plus infinity)."""
    if shift == 0:
        return value
    return (value + (1 << (shift - 1))) >> shift
