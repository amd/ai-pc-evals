# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""What a cart costs."""


def total_cents(cart):
    return sum(quantity * price for _, quantity, price in cart.lines())
