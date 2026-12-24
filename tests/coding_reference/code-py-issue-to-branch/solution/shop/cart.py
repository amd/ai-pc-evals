# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""The shopping cart: lines of (sku, quantity, unit price in cents)."""


class Cart:
    def __init__(self):
        self._lines = {}

    def add(self, sku, quantity, unit_price_cents):
        """Add a line, or raise the quantity of the line with this SKU (the newest price wins)."""
        if not sku:
            raise ValueError("a line needs a SKU")
        if type(quantity) is not int or quantity < 1:
            raise ValueError(f"quantity must be a whole number of at least 1, not {quantity!r}")
        if unit_price_cents < 0:
            raise ValueError(f"a unit price can't be below zero, got {unit_price_cents!r}")
        held = self._lines.get(sku, (0, unit_price_cents))[0]
        self._lines[sku] = (held + quantity, unit_price_cents)

    def remove(self, sku):
        """Drop the line with this SKU; a SKU that is not in the cart is a KeyError."""
        del self._lines[sku]

    def lines(self):
        """(sku, quantity, unit_price_cents) per line, in the order the SKUs were first added."""
        return [(sku, quantity, price) for sku, (quantity, price) in self._lines.items()]
