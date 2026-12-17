"""Authentication and authorisation behaviour."""


def test_missing_token_is_rejected(client):
    assert client.get("/customers").status_code == 401


def test_unknown_token_is_rejected(client, conn):
    resp = client.get("/customers", headers={"Authorization": "Bearer nope"})
    assert resp.status_code == 401


def test_login_returns_working_token(client, admin_headers):
    resp = client.post(
        "/auth/login", json={"email": "admin@example.test", "password": "admin-pass-1"}
    )
    assert resp.status_code == 200
    headers = {"Authorization": f"Bearer {resp.json()['token']}"}
    assert client.get("/admin/summary", headers=headers).status_code == 200


def test_login_with_wrong_password(client, admin_headers):
    resp = client.post(
        "/auth/login", json={"email": "admin@example.test", "password": "wrong"}
    )
    assert resp.status_code == 401


def test_non_admin_cannot_use_admin_area(client, user_headers):
    assert client.get("/admin/summary", headers=user_headers).status_code == 403
