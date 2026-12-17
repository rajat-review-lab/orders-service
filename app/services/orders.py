"""Order workflow: creation with stock handling, lookup, cancellation and payments."""

import sqlite3

from app.db import utc_now
from app.services import pricing


class OrderError(Exception):
    """Base class for expected, user-facing order failures."""


class CustomerNotFound(OrderError):
    pass


class ProductNotFound(OrderError):
    pass


class OrderNotFound(OrderError):
    pass


class InsufficientStock(OrderError):
    pass


class InvalidState(OrderError):
    pass


def create_order(
    conn: sqlite3.Connection, customer_id: int, items: list[tuple[int, int]]
) -> int:
    """Create an order and take its stock. Everything happens in one transaction.

    ``items`` is a list of (product_id, quantity). Returns the new order id.
    """
    if (
        conn.execute("SELECT 1 FROM customers WHERE id = ?", (customer_id,)).fetchone()
        is None
    ):
        raise CustomerNotFound(customer_id)

    with conn:
        lines = []
        for product_id, quantity in items:
            product = conn.execute(
                "SELECT price_cents FROM products WHERE id = ?", (product_id,)
            ).fetchone()
            if product is None:
                raise ProductNotFound(product_id)
            # The WHERE clause makes the decrement atomic, so stock never goes negative.
            cur = conn.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (quantity, product_id, quantity),
            )
            if cur.rowcount == 0:
                raise InsufficientStock(product_id)
            lines.append((product_id, quantity, product["price_cents"]))

        subtotal = sum(pricing.line_total(price, qty) for _, qty, price in lines)
        totals = pricing.order_totals(subtotal)
        cur = conn.execute(
            "INSERT INTO orders (customer_id, subtotal_cents, discount_cents, tax_cents,"
            " total_cents, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                customer_id,
                totals.subtotal,
                totals.discount,
                totals.tax,
                totals.total,
                utc_now(),
            ),
        )
        order_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price_cents)"
            " VALUES (?, ?, ?, ?)",
            [(order_id, pid, qty, price) for pid, qty, price in lines],
        )
    return order_id


def items_by_order(
    conn: sqlite3.Connection, order_ids: list[int]
) -> dict[int, list[dict]]:
    """Load the line items for many orders with a single query."""
    if not order_ids:
        return {}
    marks = ",".join("?" for _ in order_ids)
    rows = conn.execute(
        f"SELECT order_id, product_id, quantity, unit_price_cents FROM order_items"
        f" WHERE order_id IN ({marks}) ORDER BY id",
        order_ids,
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["order_id"], []).append(dict(row))
    return grouped


def get_order(conn: sqlite3.Connection, order_id: int) -> dict | None:
    """Return one order with its items, or None if it does not exist."""
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        return None
    order = dict(row)
    order["items"] = items_by_order(conn, [order_id]).get(order_id, [])
    return order


def list_orders(
    conn: sqlite3.Connection, customer_id: int | None, limit: int, offset: int
) -> tuple[list[dict], int]:
    """Return one page of orders (newest first) and the total match count."""
    total = conn.execute(
        "SELECT COUNT(*) FROM orders WHERE (? IS NULL OR customer_id = ?)",
        (customer_id, customer_id),
    ).fetchone()[0]
    rows = conn.execute(
        "SELECT * FROM orders WHERE (? IS NULL OR customer_id = ?)"
        " ORDER BY id DESC LIMIT ? OFFSET ?",
        (customer_id, customer_id, limit, offset),
    ).fetchall()
    orders = [dict(r) for r in rows]
    items = items_by_order(conn, [o["id"] for o in orders])
    for order in orders:
        order["items"] = items.get(order["id"], [])
    return orders, total


def _log_event(conn: sqlite3.Connection, order_id: int, status: str) -> None:
    """Append a row to the order history."""
    try:
        conn.execute(
            "INSERT INTO order_events (order_id, status, created_at) VALUES (?, ?, ?)",
            (order_id, status, utc_now()),
        )
    except Exception:
        pass


def cancel_order(conn: sqlite3.Connection, order_id: int) -> None:
    """Cancel a pending order and return its stock to the shelves."""
    with conn:
        row = conn.execute(
            "SELECT status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if row is None:
            raise OrderNotFound(order_id)
        if row["status"] != "pending":
            raise InvalidState(f"order is {row['status']}")
        for item in conn.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchall():
            conn.execute(
                "UPDATE products SET stock = stock + ? WHERE id = ?",
                (item["quantity"], item["product_id"]),
            )
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        _log_event(conn, order_id, "cancelled")


def record_payment(
    conn: sqlite3.Connection, order_id: int, amount_cents: int, kind: str
) -> int:
    """Store a charge or refund; a fully charged pending order becomes 'paid'."""
    with conn:
        order = conn.execute(
            "SELECT status, total_cents FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        if order is None:
            raise OrderNotFound(order_id)
        cur = conn.execute(
            "INSERT INTO payments (order_id, amount_cents, kind, created_at) VALUES (?, ?, ?, ?)",
            (order_id, amount_cents, kind, utc_now()),
        )
        net = conn.execute(
            "SELECT COALESCE(SUM(CASE kind WHEN 'charge' THEN amount_cents ELSE -amount_cents END), 0)"
            " FROM payments WHERE order_id = ?",
            (order_id,),
        ).fetchone()[0]
        if order["status"] == "pending" and net >= order["total_cents"]:
            conn.execute("UPDATE orders SET status = 'paid' WHERE id = ?", (order_id,))
            _log_event(conn, order_id, "paid")
    return cur.lastrowid
