from app.security import create_access_token, hash_password, verify_password
from tests.conftest import register_and_login


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_register_and_me(client):
    r = client.post(
        "/auth/register",
        json={"email": "Ali@Example.com", "full_name": "Ali", "password": "password123"},
    )
    assert r.status_code == 201
    assert r.json()["email"] == "ali@example.com"
    assert "password" not in r.text
    headers = register_and_login(client, "ali@example.com", "password123")
    assert client.get("/auth/me", headers=headers).json()["full_name"] == "Ali"


def test_duplicate_email_rejected(client):
    body = {"email": "x@example.com", "full_name": "X", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409


def test_short_password_rejected(client):
    r = client.post(
        "/auth/register", json={"email": "y@example.com", "full_name": "Y", "password": "short"}
    )
    assert r.status_code == 422


def test_wrong_password(client):
    register_and_login(client)
    r = client.post("/auth/login", data={"username": "aoun@example.com", "password": "nope-nope"})
    assert r.status_code == 401


def test_protected_routes_need_token(client):
    assert client.get("/projects").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/projects", headers=bad).status_code == 401


def test_expired_token_rejected(client, auth):
    token = create_access_token("1", ttl_minutes=-1)
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_password_hashing_roundtrip():
    stored = hash_password("correct horse")
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong horse", stored)
    assert not verify_password("anything", "garbage")
    assert hash_password("same") != hash_password("same")  # salted
