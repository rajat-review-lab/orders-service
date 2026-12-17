"""Product catalogue endpoints. Creating products is restricted to admins."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth import User, current_user, require_admin
from app.db import get_db, page_of, page_window
from app.models import Page, Product, ProductIn

router = APIRouter(prefix="/products", tags=["products"])


@router.post("", response_model=Product, status_code=status.HTTP_201_CREATED)
def create_product(
    body: ProductIn,
    conn: sqlite3.Connection = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict:
    """Add a product to the catalogue. SKUs are unique."""
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO products (sku, name, price_cents, stock, category)"
                " VALUES (?, ?, ?, ?, ?)",
                (body.sku, body.name, body.price_cents, body.stock, body.category),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "sku already exists")
    return dict(
        conn.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    )


# Public sort keys mapped to the real column names; anything else is rejected.
SORT_COLUMNS = {"id": "id", "name": "name", "price": "price_cents"}


@router.get("", response_model=Page[Product])
def list_products(
    category: str | None = Query(None, max_length=40),
    sort: str = Query("id"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """List products, optionally for one category, sorted by id, name or price."""
    order_by = SORT_COLUMNS.get(sort)
    if order_by is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "sort must be one of: id, name, price"
        )
    limit, offset = page_window(page, size)
    total = conn.execute(
        "SELECT COUNT(*) FROM products WHERE (? IS NULL OR category = ?)",
        (category, category),
    ).fetchone()[0]
    rows = conn.execute(
        f"SELECT * FROM products WHERE (? IS NULL OR category = ?)"
        f" ORDER BY {order_by}, id LIMIT ? OFFSET ?",
        (category, category, limit, offset),
    ).fetchall()
    return page_of([dict(r) for r in rows], page, size, total)


@router.get("/{product_id}", response_model=Product)
def get_product(
    product_id: int,
    conn: sqlite3.Connection = Depends(get_db),
    _user: User = Depends(current_user),
) -> dict:
    """Fetch a single product or answer 404."""
    row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "product not found")
    return dict(row)
