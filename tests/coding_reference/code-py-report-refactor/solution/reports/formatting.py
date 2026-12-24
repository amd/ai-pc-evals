# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""How every report writes amounts and rates."""


def format_money(cents):
    """*cents* as dollars: ``$1,234.50``, and ``-$12.50`` for a negative amount."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}${whole:,}.{part:02d}"


def format_percent(basis_points):
    """*basis_points* as a percentage with one decimal; halves round away from zero and zero has no sign."""
    tenths = (abs(basis_points) + 5) // 10
    sign = "-" if basis_points < 0 and tenths else ""
    return f"{sign}{tenths // 10}.{tenths % 10}%"
