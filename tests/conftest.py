"""Shared pytest fixtures: an isolated SQLite file per test plus ready-made users and data."""

import pytest
from fastapi.testclient import TestClient

from app import auth, db
from app.main import app


@pytest.fixture()
def conn(tmp_path, monkeypatch):
    """A connection to a fresh database file; the app under test uses the same file."""
    monkeypatch.setenv("ORDERS_DB", str(tmp_path / "test.db"))
    db.init_db()
    connection = db.connect()
    yield connection
    connection.close()


@pytest.fixture()
def client(conn):
    return TestClient(app)


@pytest.fixture()
def admin_headers(conn):
    token = auth.create_user(conn, "admin@example.test", "admin-pass-1", is_admin=True)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def user_headers(conn):
    token = auth.create_user(conn, "staff@example.test", "staff-pass-1")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def customer_id(client, user_headers):
    resp = client.post(
        "/customers",
        json={"name": "Asha Verma", "email": "asha@example.test"},
        headers=user_headers,
    )
    return resp.json()["id"]


@pytest.fixture()
def product(client, admin_headers):
    body = {"sku": "MUG-001", "name": "Enamel mug", "price_cents": 2500, "stock": 10}
    return client.post("/products", json=body, headers=admin_headers).json()
