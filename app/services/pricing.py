"""Pricing rules: line totals, volume discounts and sales tax, all in integer cents."""

from dataclasses import dataclass

# (minimum subtotal in cents, discount percent), highest tier first.
DISCOUNT_TIERS = ((50_000, 10), (20_000, 5))
TAX_RATE_BPS = 825  # 8.25% expressed in basis points
PROMO_CODES = {"WELCOME10": 0.10, "SPRING7": 0.07}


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

    Tiers are cheked from the highest threshold down so the biggest discount wins.
    """
    for threshold, percent in DISCOUNT_TIERS:
        if subtotal >= threshold:
            return subtotal * percent // 100
    return 0


def tax_cents(taxable: int) -> int:
    """Sales tax rounded half up to the nearest cent."""
    return (taxable * TAX_RATE_BPS + 5_000) // 10_000


def promo_discount_cents(subtotal: int, code: str | None) -> int:
    """Discount for a promo code; unknown or missing codes give no discount."""
    rate = PROMO_CODES.get((code or "").upper(), 0)
    return int(subtotal * rate)


def order_totals(subtotal: int, promo_code: str | None = None) -> Totals:
    """Apply the best discount first, then tax on the discounted amount."""
    discount = max(discount_cents(subtotal), promo_discount_cents(subtotal, promo_code))
    tax = tax_cents(subtotal - discount)
    return Totals(
        subtotal=subtotal, discount=discount, tax=tax, total=subtotal - discount + tax
    )
