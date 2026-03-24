from uuid import uuid4

import jwt

from app.core.config import get_settings


def test_info(client):
    res = client.get("/_info")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_dummy_login(client):
    res = client.post("/dummyLogin", json={"role": "user"})
    assert res.status_code == 200
    data = res.json()
    assert "token" in data
    assert data["token"]


def test_dummy_login_invalid_role(client):
    res = client.post("/dummyLogin", json={"role": "invalid"})
    assert res.status_code == 400


def test_register_and_login(client):
    email = f"new_{uuid4().hex[:8]}@example.com"
    password = "password123"

    res = client.post(
        "/register",
        json={"email": email, "password": password, "role": "user"},
    )
    assert res.status_code == 200
    assert res.json()["user"]["email"] == email

    login = client.post(
        "/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    assert login.json()["token"]


def test_login_wrong_password(client):
    email = f"wrong_{uuid4().hex[:8]}@example.com"
    password = "password123"

    reg = client.post(
        "/register",
        json={"email": email, "password": password, "role": "user"},
    )
    assert reg.status_code == 200

    res = client.post(
        "/login",
        json={"email": email, "password": "bad-password"},
    )
    assert res.status_code == 401


def test_login_nonexistent_user(client):
    res = client.post(
        "/login",
        json={"email": "noone@example.com", "password": "doesntmatter"},
    )
    assert res.status_code == 401


def test_access_with_fake_token(client):
    settings = get_settings()
    fake_token = jwt.encode(
        {"user_id": "non-existent-id", "role": "user"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    res = client.get(
        "/bookings/my",
        headers={"Authorization": f"Bearer {fake_token}"},
    )
    assert res.status_code == 401