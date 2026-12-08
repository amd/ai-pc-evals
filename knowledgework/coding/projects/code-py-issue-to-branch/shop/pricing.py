"""What a cart costs."""


def total_cents(cart):
    return sum(quantity * price for _, quantity, price in cart.lines())
