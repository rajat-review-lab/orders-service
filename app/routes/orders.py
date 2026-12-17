"""Order endpoints: place, list, fetch and cancel orders."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import User, current_user
from app.db import get_db, page_of, page_window
from app.models import Order, OrderIn, Page
from app.services import orders as order_service

router = APIRouter(prefix="/orders", tags=["orders"])


def _http_error(exc: order_service.OrderError) -> HTTPException:
    """Map a service-level failure to the matching HTTP status."""
    if isinstance(
        exc,
        (
            order_service.CustomerNotFound,
            order_service.ProductNotFound,
            order_service.OrderNotFound,
        ),
    ):
        return HTTPException(status.HTTP_404_NOT_FOUND, f"{type(exc).__name__}: {exc}")
    return HTTPException(status.HTTP_409_CONFLICT, f"{type(exc).__name__}: {exc}")


@router.post("", response_model=Order, status_code=status.HTTP_201_CREATED)
def place_order(
    body: OrderIn,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Place an order for a customer; stock is reserved immediately."""
    try:
        order_id = order_service.create_order(
            conn, body.customer_id, [(i.product_id, i.quantity) for i in body.items]
        )
    except order_service.OrderError as exc:
        raise _http_error(exc)
    return order_service.get_order(conn, order_id)


@router.get("", response_model=Page[Order])
def list_orders(
    customer_id: int | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """List orders, newest first, optionally for a single customer."""
    limit, offset = page_window(page, size)
    rows, total = order_service.list_orders(conn, customer_id, limit, offset)
    return page_of(rows, page, size, total)


@router.get("/{order_id}", response_model=Order)
def get_order(
    order_id: int,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Fetch one order with its items."""
    order = order_service.get_order(conn, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "order not found")
    return order


@router.post("/{order_id}/cancel", response_model=Order)
def cancel_order(
    order_id: int,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Cancel a pending order."""
    try:
        order_service.cancel_order(conn, order_id)
    except order_service.OrderError as exc:
        raise _http_error(exc)
    return order_service.get_order(conn, order_id)
