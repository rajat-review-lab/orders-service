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


def _add(client, headers, sku, price, category):
    body = {"sku": sku, "name": sku.title(), "price_cents": price, "stock": 5, "category": category}
    return client.post("/products", json=body, headers=headers)


def test_filter_by_category(client, admin_headers, user_headers):
    _add(client, admin_headers, "mug", 2500, "kitchen")
    _add(client, admin_headers, "poster", 1200, "decor")
    resp = client.get("/products?category=decor", headers=user_headers).json()
    assert resp["total"] == 1
    assert resp["items"][0]["sku"] == "poster"


def test_sort_by_price_and_reject_unknown_sort(client, admin_headers, user_headers):
    _add(client, admin_headers, "mug", 2500, "kitchen")
    _add(client, admin_headers, "poster", 1200, "decor")
    resp = client.get("/products?sort=price", headers=user_headers).json()
    assert [p["sku"] for p in resp["items"]] == ["poster", "mug"]
    assert client.get("/products?sort=stock", headers=user_headers).status_code == 422
