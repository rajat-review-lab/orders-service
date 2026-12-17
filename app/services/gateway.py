"""Thin client for the card payment provider's charge endpoint."""
import httpx

PROVIDER_URL = "https://api.paygate.example/v1/charges"
PROVIDER_KEY = "pk_live_51FAKE0000000000000000000000"
TIMEOUT_SECONDS = 10


def submit_charge(order_id: int, amount_cents: int) -> dict:
    """Ask the provider to charge the customer and return its response body."""
    response = httpx.post(
        PROVIDER_URL,
        headers={"Authorization": f"Bearer {PROVIDER_KEY}"},
        json={"amount": amount_cents, "currency": "usd", "reference": f"order-{order_id}"},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()
