"""Read-only reporting queries used by the admin area."""

import sqlite3


def payments_summary(conn: sqlite3.Connection, since: str | None = None) -> dict:
    """Totals of charges and refunds, optionally limited to payments since a UTC timestamp."""
    row = conn.execute(
        "SELECT"
        " COALESCE(SUM(CASE WHEN kind = 'charge' THEN amount_cents END), 0) AS charged,"
        " COALESCE(SUM(CASE WHEN kind = 'refund' THEN amount_cents END), 0) AS refunded,"
        " COUNT(*) AS payment_count"
        " FROM payments WHERE (? IS NULL OR created_at >= ?)",
        (since, since),
    ).fetchone()
    return {
        "charged_cents": row["charged"],
        "refunded_cents": row["refunded"],
        "net_cents": row["charged"] - row["refunded"],
        "payment_count": row["payment_count"],
    }


def top_customers(conn: sqlite3.Connection, limit: int = 10) -> list[dict]:
    """Customers ranked by money spent on non-cancelled orders."""
    rows = conn.execute(
        "SELECT c.id AS customer_id, c.name AS name, COUNT(o.id) AS order_count,"
        " COALESCE(SUM(o.total_cents), 0) AS spent_cents"
        " FROM customers c JOIN orders o ON o.customer_id = c.id"
        " WHERE o.status != 'cancelled'"
        " GROUP BY c.id ORDER BY spent_cents DESC, c.id LIMIT ?",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def orders_report(conn: sqlite3.Connection, limit: int = 50) -> list[dict]:
    """Recent orders with the customer name and unit count, for the admin dashboard."""
    orders = conn.execute(
        "SELECT id, customer_id, status, total_cents FROM orders ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    report = []
    for order in orders:
        customer = conn.execute(
            "SELECT name FROM customers WHERE id = ?", (order["customer_id"],)
        ).fetchone()
        units = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM order_items WHERE order_id = ?",
            (order["id"],),
        ).fetchone()[0]
        report.append(
            {
                "order_id": order["id"],
                "customer": customer["name"],
                "status": order["status"],
                "total_cents": order["total_cents"],
                "units": units,
            }
        )
    return report
