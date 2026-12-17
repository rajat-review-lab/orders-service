"""Unit tests for the pricing rules; no database or HTTP involved."""

from app.services import pricing


def test_discount_tiers():
    assert pricing.discount_cents(19_999) == 0
    assert pricing.discount_cents(20_000) == 1_000
    assert pricing.discount_cents(50_000) == 5_000


def test_tax_rounds_half_up():
    assert pricing.tax_cents(1_000) == 83  # 82.5 rounds up
    assert pricing.tax_cents(1) == 0


def test_order_totals_apply_discount_before_tax():
    totals = pricing.order_totals(20_000)
    assert totals.discount == 1_000
    assert totals.tax == 1_568
    assert totals.total == 20_568


def test_promo_code_is_case_insensitive():
    assert pricing.promo_discount_cents(10_000, "welcome10") == 1_000
    assert pricing.promo_discount_cents(10_000, "unknown") == 0


def test_best_discount_wins():
    totals = pricing.order_totals(50_000, promo_code="SPRING7")
    assert totals.discount == 5_000
