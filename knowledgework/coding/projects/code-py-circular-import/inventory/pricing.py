# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Everything about prices: rounding, bulk discounts, shipping and order totals."""
from fractions import Fraction

from inventory.models import Item

#: Orders below this many cents pay for one shipping box.
FREE_SHIPPING_FROM = 5000
#: The item charged for shipping.
SHIPPING_BOX = Item("BOX", "Shipping box", 450)

#: (at least this many, percent off), biggest first.
_BULK_STEPS = [(100, 15), (20, 10), (5, 5)]


def round_price(amount):
    """*amount* of cents (a whole number, a Fraction or a float) as whole cents; halves round up."""
    return int((Fraction(amount) * 2 + 1) // 2)


def bulk_discount(quantity):
    """The percentage taken off a line of *quantity* pieces."""
    for at_least, percent in _BULK_STEPS:
        if quantity >= at_least:
            return percent
    return 0


def order_total(lines):
    """What an order costs, in cents. *lines* is a list of ``(item, quantity)``.

    Each line gets its bulk discount; an order that comes to less than FREE_SHIPPING_FROM pays for one
    SHIPPING_BOX on top. An order without lines costs nothing.
    """
    if not lines:
        return 0
    goods = sum(item.line_total(quantity, bulk_discount(quantity)) for item, quantity in lines)
    if goods < FREE_SHIPPING_FROM:
        goods += SHIPPING_BOX.line_total(1)
    return goods
