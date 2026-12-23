# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Rounding of amounts. Depends on nothing else in the package, so anything may import it."""
from fractions import Fraction


def round_price(amount):
    """*amount* of cents (a whole number, a Fraction or a float) as whole cents; halves round up."""
    return int((Fraction(amount) * 2 + 1) // 2)
