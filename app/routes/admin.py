"""Admin area: payment recording and reports. Every endpoint requires an admin token."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import User, require_admin
from app.db import get_db
from app.models import PaymentIn, PaymentsSummary, TopCustomer
from app.services import orders as order_service
from app.services import gateway, reports

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/summary", response_model=PaymentsSummary)
def payments_summary(
    since: str | None = Query(
        None, description="UTC timestamp, e.g. 2026-01-01T00:00:00Z"
    ),
    conn: sqlite3.Connection = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict:
    """Charges, refunds and net revenue."""
    return reports.payments_summary(conn, since)


@router.get("/customers/top", response_model=list[TopCustomer])
def top_customers(
    limit: int = Query(10, ge=1, le=50),
    conn: sqlite3.Connection = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[dict]:
    """Best customers by spend."""
    return reports.top_customers(conn, limit)


@router.post("/orders/{order_id}/payments", status_code=status.HTTP_201_CREATED)
def add_payment(
    order_id: int,
    body: PaymentIn,
    conn: sqlite3.Connection = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict:
    """Record a charge or refund against an order."""
    try:
        payment_id = order_service.record_payment(
            conn, order_id, body.amount_cents, body.kind
        )
    except order_service.OrderNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    return {"id": payment_id}


@router.post("/orders/{order_id}/charge", status_code=status.HTTP_201_CREATED)
def charge_order(
    order_id: int,
    conn: sqlite3.Connection = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict:
    """Charge the customer's card for the order total and record the payment."""
    order = order_service.get_order(conn, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    result = gateway.submit_charge(order_id, order["total_cents"])
    payment_id = order_service.record_payment(conn, order_id, order["total_cents"], "charge")
    return {"id": payment_id, "provider_reference": result.get("id")}
