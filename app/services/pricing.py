"""Pricing rules: line totals, volume discounts and sales tax, all in integer cents."""

from dataclasses import dataclass

# (minimum subtotal in cents, discount percent), highest tier first.
DISCOUNT_TIERS = ((50_000, 10), (20_000, 5))
TAX_RATE_BPS = 825  # 8.25% expressed in basis points


@dataclass(frozen=True)
class Totals:
    """Breakdown of what a customer pays for an order."""

    subtotal: int
    discount: int
    tax: int
    total: int


def line_total(unit_price_cents: int, quantity: int) -> int:
    """Price of one order line."""
    return unit_price_cents * quantity


def discount_cents(subtotal: int) -> int:
    """Return the volume discount for a subtotal.

    Tiers are checked from the highest threshold down so the biggest discount wins.
    """
    for threshold, percent in DISCOUNT_TIERS:
        if subtotal >= threshold:
            return subtotal * percent // 100
    return 0


def tax_cents(taxable: int) -> int:
    """Sales tax rounded half up to the nearest cent."""
    return (taxable * TAX_RATE_BPS + 5_000) // 10_000


def order_totals(subtotal: int) -> Totals:
    """Apply the discount first, then tax on the discounted amount."""
    discount = discount_cents(subtotal)
    tax = tax_cents(subtotal - discount)
    return Totals(
        subtotal=subtotal, discount=discount, tax=tax, total=subtotal - discount + tax
    )
