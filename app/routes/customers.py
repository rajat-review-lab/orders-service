"""Customer endpoints: registration, listing and lookup by id."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import User, current_user
from app.db import get_db, page_of, page_window, utc_now
from app.models import Customer, CustomerIn, Order, Page
from app.services import orders as order_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=Customer, status_code=status.HTTP_201_CREATED)
def create_customer(
    body: CustomerIn,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Register a customer; emails are unique and stored lower-case."""
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO customers (name, email, created_at) VALUES (?, ?, ?)",
                (body.name, body.email.lower(), utc_now()),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "email already registered")
    return dict(
        conn.execute(
            "SELECT * FROM customers WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    )


@router.get("", response_model=Page[Customer])
def list_customers(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """List customers, oldest first."""
    limit, offset = page_window(page, size)
    total = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    rows = conn.execute(
        "SELECT * FROM customers ORDER BY id LIMIT ? OFFSET ?", (limit, offset)
    ).fetchall()
    return page_of([dict(r) for r in rows], page, size, total)


@router.get("/{customer_id}", response_model=Customer)
def get_customer(
    customer_id: int,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Fetch a single customer or answer 404."""
    row = conn.execute(
        "SELECT * FROM customers WHERE id = ?", (customer_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "customer not found")
    return dict(row)


@router.get("/{customer_id}/orders", response_model=Page[Order])
def customer_orders(
    customer_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Order history for one customer, newest first."""
    exists = conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone()
    if exists is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "customer not found")
    offset = page * size
    rows, total = order_service.list_orders(conn, customer_id, size, offset)
    return page_of(rows, page, size, total)
