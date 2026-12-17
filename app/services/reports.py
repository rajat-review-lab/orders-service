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
