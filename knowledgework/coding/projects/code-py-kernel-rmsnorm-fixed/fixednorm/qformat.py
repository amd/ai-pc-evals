# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Number formats of the normalisation stage: int16 lines, gains and outputs in Q4.12."""

INT16_MIN, INT16_MAX = -(1 << 15), (1 << 15) - 1
FRACTION_BITS = 12
ONE = 1 << FRACTION_BITS          # 1.0 in Q4.12


def sat16(value):
    """Clamp to the int16 range."""
    return INT16_MIN if value < INT16_MIN else INT16_MAX if value > INT16_MAX else value


def to_q12(value):
    """A real number as a saturated Q4.12 int16, rounded to nearest (halves away from zero)."""
    scaled = abs(value) * ONE
    whole = int(scaled + 0.5)
    return sat16(-whole if value < 0 else whole)


def from_q12(raw):
    """A Q4.12 value as a float."""
    return raw / ONE
