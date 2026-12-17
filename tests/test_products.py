"""Product catalogue endpoints."""


def test_admin_can_create_product(product):
    assert product["sku"] == "MUG-001"
    assert product["category"] == "general"


def test_staff_cannot_create_product(client, user_headers):
    body = {"sku": "X-1", "name": "Thing", "price_cents": 100, "stock": 1}
    assert client.post("/products", json=body, headers=user_headers).status_code == 403


def test_duplicate_sku_conflicts(client, admin_headers, product):
    body = {"sku": "MUG-001", "name": "Another", "price_cents": 100, "stock": 1}
    assert client.post("/products", json=body, headers=admin_headers).status_code == 409


def test_list_products(client, user_headers, product):
    resp = client.get("/products", headers=user_headers).json()
    assert resp["total"] == 1
    assert resp["items"][0]["id"] == product["id"]
