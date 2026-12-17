"""Admin payments and reports."""


def _place(client, headers, customer_id, product_id, quantity=1):
    body = {
        "customer_id": customer_id,
        "items": [{"product_id": product_id, "quantity": quantity}],
    }
    return client.post("/orders", json=body, headers=headers).json()


def test_full_charge_marks_order_paid(client, admin_headers, customer_id, product):
    order = _place(client, admin_headers, customer_id, product["id"])
    resp = client.post(
        f"/admin/orders/{order['id']}/payments",
        json={"amount_cents": order["total_cents"], "kind": "charge"},
        headers=admin_headers,
    )
    assert resp.status_code == 201
    assert (
        client.get(f"/orders/{order['id']}", headers=admin_headers).json()["status"]
        == "paid"
    )


def test_payment_for_unknown_order(client, admin_headers):
    resp = client.post(
        "/admin/orders/42/payments", json={"amount_cents": 100}, headers=admin_headers
    )
    assert resp.status_code == 404


def test_summary_nets_refunds(client, admin_headers, customer_id, product):
    order = _place(client, admin_headers, customer_id, product["id"])
    url = f"/admin/orders/{order['id']}/payments"
    client.post(
        url, json={"amount_cents": 2000, "kind": "charge"}, headers=admin_headers
    )
    client.post(
        url, json={"amount_cents": 500, "kind": "refund"}, headers=admin_headers
    )
    summary = client.get("/admin/summary", headers=admin_headers).json()
    assert summary == {
        "charged_cents": 2000,
        "refunded_cents": 500,
        "net_cents": 1500,
        "payment_count": 2,
    }


def test_top_customers(client, admin_headers, customer_id, product):
    _place(client, admin_headers, customer_id, product["id"], 2)
    top = client.get("/admin/customers/top", headers=admin_headers).json()
    assert top[0]["customer_id"] == customer_id
    assert top[0]["order_count"] == 1


def test_charge_order_records_payment(client, admin_headers, customer_id, product, monkeypatch):
    from app.services import gateway

    monkeypatch.setattr(gateway, "submit_charge", lambda order_id, amount: {"id": "ch_test_1"})
    order = _place(client, admin_headers, customer_id, product["id"])
    resp = client.post(f"/admin/orders/{order['id']}/charge", headers=admin_headers)
    assert resp.status_code == 201
    assert resp.json()["provider_reference"] == "ch_test_1"
    assert client.get(f"/orders/{order['id']}", headers=admin_headers).json()["status"] == "paid"
