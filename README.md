# orders-service

A small order management API for an online shop. It keeps customers, products,
orders and payments in SQLite and exposes them over HTTP with FastAPI.

## Conventions

- Money is always an integer number of cents (`total_cents`, `price_cents`).
- Timestamps are UTC, formatted as `2026-01-31T09:15:00Z`.
- List endpoints take `page` (starting at 1) and `size` (1 to 100, default 20)
  and return `{"items": [...], "page": 1, "size": 20, "total": 134}`.
- Authentication is a bearer token: `Authorization: Bearer <token>`.

## Running

    python -m venv .venv
    source .venv/bin/activate    # on Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

The database file defaults to `orders.db`; set `ORDERS_DB` to change it.
Tables are created on startup. Create the first admin from a Python shell:

    from app import auth, db
    db.init_db()
    print(auth.create_user(db.connect(), "admin@example.com", "choose-a-password", is_admin=True))

## Project layout

- `app/main.py` creates the FastAPI app and registers the routers.
- `app/routes/` holds the HTTP layer: validation, auth dependencies and status codes.
- `app/services/` holds business rules (pricing, order workflow, reports).
- `app/db.py` owns the SQLite schema and connection handling.
- `app/auth.py` issues and checks bearer tokens.
- `tests/` has one test module per area; fixtures live in `tests/conftest.py`.

## Endpoints

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/login` | email and password in, new token out |
| POST/GET | `/customers`, `/customers/{id}` | any signed-in user |
| POST/GET | `/products`, `/products/{id}` | creating needs admin |
| POST/GET | `/orders`, `/orders/{id}` | order response includes `total_cents` |
| POST | `/orders/{id}/cancel` | pending orders only, stock goes back |
| GET | `/admin/summary` | charges, refunds and net, optional `since` |
| GET | `/admin/customers/top` | best customers by spend |
| POST | `/admin/orders/{id}/payments` | record a charge or refund |

An order gets a 5% discount from 200.00 and 10% from 500.00, then 8.25% tax
on the discounted amount. Orders are placed and paid in separate steps: a
pending order becomes `paid` once charges cover its total.

## Tests

    pytest

Each test runs against its own temporary SQLite file.
