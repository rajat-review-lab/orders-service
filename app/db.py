"""SQLite access helpers: connections, schema creation and small query utilities.

All timestamps are stored as UTC ISO-8601 strings and all money as integer cents.
"""

import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    token_hash TEXT UNIQUE,
    is_admin INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents > 0),
    stock INTEGER NOT NULL CHECK (stock >= 0),
    category TEXT NOT NULL DEFAULT 'general'
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (id),
    status TEXT NOT NULL DEFAULT 'pending',
    subtotal_cents INTEGER NOT NULL,
    discount_cents INTEGER NOT NULL,
    tax_cents INTEGER NOT NULL,
    total_cents INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products (id),
    quantity INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (id),
    amount_cents INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('charge', 'refund')),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_items_order ON order_items (order_id);
"""


def db_path() -> str:
    """Return the database file path, configurable through ORDERS_DB."""
    return os.environ.get("ORDERS_DB", "orders.db")


def connect() -> sqlite3.Connection:
    """Open a connection with dict-like rows and foreign keys enforced."""
    # check_same_thread is off because FastAPI runs sync handlers in a thread pool.
    conn = sqlite3.connect(db_path(), timeout=10, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    """FastAPI dependency: one connection per request, always closed."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    """Create all tables and indexes if they do not exist yet."""
    with closing(connect()) as conn:
        conn.executescript(SCHEMA)


def utc_now() -> str:
    """Current time in UTC as an ISO-8601 string with a trailing Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def placeholders(count: int) -> str:
    """Return ``count`` comma-separated SQL parameter markers, e.g. '?,?,?'.

    Only the markers are interpolated into a query; the values are still bound.
    """
    return ",".join("?" * count)


def page_window(page: int, size: int) -> tuple[int, int]:
    """Translate a 1-based page number into (limit, offset)."""
    return size, (page - 1) * size


def page_of(items: list[dict], page: int, size: int, total: int) -> dict:
    """Wrap a list of rows in the standard paginated response body."""
    return {"items": items, "page": page, "size": size, "total": total}
