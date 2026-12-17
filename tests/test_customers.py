"""Customer endpoints, including pagination."""


def _create(client, headers, n):
    return client.post(
        "/customers",
        json={"name": f"Customer {n}", "email": f"c{n}@example.test"},
        headers=headers,
    )


def test_create_and_fetch(client, user_headers):
    created = _create(client, user_headers, 1)
    assert created.status_code == 201
    fetched = client.get(f"/customers/{created.json()['id']}", headers=user_headers)
    assert fetched.json()["email"] == "c1@example.test"


def test_duplicate_email_conflicts(client, user_headers):
    _create(client, user_headers, 1)
    assert _create(client, user_headers, 1).status_code == 409


def test_missing_customer_is_404(client, user_headers):
    assert client.get("/customers/999", headers=user_headers).status_code == 404


def test_pagination_starts_at_first_page(client, user_headers):
    for n in range(1, 6):
        _create(client, user_headers, n)
    first = client.get("/customers?page=1&size=2", headers=user_headers).json()
    second = client.get("/customers?page=2&size=2", headers=user_headers).json()
    assert [c["name"] for c in first["items"]] == ["Customer 1", "Customer 2"]
    assert [c["name"] for c in second["items"]] == ["Customer 3", "Customer 4"]
    assert first["total"] == 5


def test_order_history_reports_total(client, user_headers, customer_id, product):
    body = {"customer_id": customer_id, "items": [{"product_id": product["id"], "quantity": 1}]}
    client.post("/orders", json=body, headers=user_headers)
    resp = client.get(f"/customers/{customer_id}/orders", headers=user_headers).json()
    assert resp["total"] == 1
    assert client.get("/customers/999/orders", headers=user_headers).status_code == 404
