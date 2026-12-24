# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The monthly summary per region, as plain text."""


def _fmt_money(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}${abs(cents) / 100:,.2f}"


def _fmt_pct(basis_points):
    tenths = (abs(basis_points) + 5) // 10
    sign = "-" if basis_points < 0 and tenths else ""
    return f"{sign}{tenths / 10}%"


def margin_bp(revenue_cents, cost_cents):
    """Profit as a share of revenue, in basis points (hundredths of a percent), to the nearest one (halves go
    up); 0 when there is no revenue."""
    if revenue_cents <= 0:
        return 0
    profit = revenue_cents - cost_cents
    return (2 * profit * 10000 + revenue_cents) // (2 * revenue_cents)


def render_summary(rows):
    """The summary as text, one line per region in the order given and a line for the total; README.md shows
    the layout."""
    out = []
    revenue_total = cost_total = 0
    for row in rows:
        revenue, cost = row["revenue_cents"], row["cost_cents"]
        revenue_total += revenue
        cost_total += cost
        out.append(_line(row["region"], revenue, cost))
    out.append(_line("Total", revenue_total, cost_total))
    return "\n".join(out) + "\n"


def _line(label, revenue, cost):
    return (f"{label}: revenue {_fmt_money(revenue)}, profit {_fmt_money(revenue - cost)}, "
            f"margin {_fmt_pct(margin_bp(revenue, cost))}")
