# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""How every report writes amounts and rates."""


def format_money(cents):
    """*cents* as dollars."""
    if cents < 0:
        return "-" + format_money(-cents)
    return f"${cents / 100:,.2f}"


def format_percent(basis_points):
    """*basis_points* as a percentage with one decimal."""
    return f"{round(basis_points / 100, 1)}%"
