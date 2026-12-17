"""Order placement, stock handling and cancellation."""


def _order(client, headers, customer_id, product_id, quantity):
    body = {
        "customer_id": customer_id,
        "items": [{"product_id": product_id, "quantity": quantity}],
    }
    return client.post("/orders", json=body, headers=headers)


def test_place_order_computes_totals(client, user_headers, customer_id, product):
    resp = _order(client, user_headers, customer_id, product["id"], 2)
    assert resp.status_code == 201
    order = resp.json()
    assert order["subtotal_cents"] == 5000
    assert order["tax_cents"] == 413
    assert order["total_cents"] == 5413
    assert order["status"] == "pending"


def test_stock_is_reduced(client, user_headers, customer_id, product):
    _order(client, user_headers, customer_id, product["id"], 3)
    stock = client.get(f"/products/{product['id']}", headers=user_headers).json()[
        "stock"
    ]
    assert stock == 7


def test_insufficient_stock_conflicts(client, user_headers, customer_id, product):
    assert (
        _order(client, user_headers, customer_id, product["id"], 11).status_code == 409
    )


def test_unknown_customer_is_404(client, user_headers, product):
    assert _order(client, user_headers, 999, product["id"], 1).status_code == 404


def test_cancel_restores_stock(client, user_headers, customer_id, product):
    order = _order(client, user_headers, customer_id, product["id"], 4).json()
    resp = client.post(f"/orders/{order['id']}/cancel", headers=user_headers)
    assert resp.json()["status"] == "cancelled"
    stock = client.get(f"/products/{product['id']}", headers=user_headers).json()[
        "stock"
    ]
    assert stock == 10


def test_cancel_twice_conflicts(client, user_headers, customer_id, product):
    order = _order(client, user_headers, customer_id, product["id"], 1).json()
    client.post(f"/orders/{order['id']}/cancel", headers=user_headers)
    assert (
        client.post(f"/orders/{order['id']}/cancel", headers=user_headers).status_code
        == 409
    )


def test_list_orders_for_customer(client, user_headers, customer_id, product):
    _order(client, user_headers, customer_id, product["id"], 1)
    _order(client, user_headers, customer_id, product["id"], 2)
    resp = client.get(f"/orders?customer_id={customer_id}", headers=user_headers).json()
    assert resp["total"] == 2
    assert resp["items"][0]["items"][0]["quantity"] == 2


def test_cancel_writes_history(client, conn, user_headers, customer_id, product):
    order = _order(client, user_headers, customer_id, product["id"], 1).json()
    client.post(f"/orders/{order['id']}/cancel", headers=user_headers)
    rows = conn.execute("SELECT status FROM order_events WHERE order_id = ?", (order["id"],)).fetchall()
    assert [r["status"] for r in rows] == ["cancelled"]
