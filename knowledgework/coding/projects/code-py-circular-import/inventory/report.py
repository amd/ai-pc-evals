# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The stock report the shop prints on Mondays."""
from inventory.models import Stock
from inventory.pricing import bulk_discount


def _dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def stock_report(stocks):
    """One line per stock entry, sorted by SKU, and the value of everything on hand.

    A line ends with ``(bulk)`` when selling the whole shelf in one order would earn a bulk discount.
    """
    if not all(isinstance(stock, Stock) for stock in stocks):
        raise TypeError("stock_report takes Stock entries")
    lines = []
    total = 0
    for stock in sorted(stocks, key=lambda entry: entry.item.sku):
        value = stock.value()
        total += value
        note = " (bulk)" if bulk_discount(stock.on_hand) else ""
        lines.append(f"{stock.item.sku}  {stock.item.name}: {stock.on_hand} on hand, {_dollars(value)}{note}")
    lines.append(f"Total: {_dollars(total)}")
    return "\n".join(lines) + "\n"
