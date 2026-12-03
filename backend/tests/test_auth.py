from fastapi.testclient import TestClient

from app.database import init_db
from app.main import app
from app.routers import auth as auth_router

init_db()
client = TestClient(app)


def test_demo_login_and_me():
    r = client.post("/api/auth/demo")
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alex.morgan@example.com"


def test_login_with_demo_email_needs_no_password():
    r = client.post("/api/auth/login", json={"email": "alex.morgan@example.com", "password": ""})
    assert r.status_code == 200


def test_unknown_user_rejected():
    r = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"})
    assert r.status_code == 401


def test_register_and_login_flow():
    r = client.post(
        "/api/auth/register",
        json={"email": "khoi@example.com", "password": "secret123", "name": "Anh Khoi"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "khoi@example.com"
    assert body["user"]["auth_provider"] == "local"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={"email": "KHOI@example.com", "password": "secret123", "name": "Dup"},
    )
    assert dup.status_code == 409

    # Login with valid password succeeds
    ok = client.post("/api/auth/login", json={"email": "khoi@example.com", "password": "secret123"})
    assert ok.status_code == 200

    # Login with wrong password fails
    bad = client.post("/api/auth/login", json={"email": "khoi@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_google_firebase_signup_and_account_linking(monkeypatch):
    # 1. Pure Google Sign-Up (new email)
    monkeypatch.setattr(
        auth_router,
        "verify_firebase_id_token",
        lambda token: {
            "uid": "fb_uid_google_1",
            "email": "google.user@example.com",
            "name": "Google User",
            "picture": "https://example.com/avatar.png",
            "email_verified": True,
        },
    )
    r = client.post("/api/auth/google", json={"id_token": "fake-firebase-id-token-123"})
    assert r.status_code == 200
    data = r.json()
    assert data["user"]["auth_provider"] == "google"
    assert data["user"]["avatar_url"] == "https://example.com/avatar.png"

    # Google-only user cannot login with empty/wrong local password
    local_try = client.post(
        "/api/auth/login", json={"email": "google.user@example.com", "password": "anypassword"}
    )
    assert local_try.status_code == 401

    # 2. Existing local user signs in with Google -> links account (auth_provider='both')
    monkeypatch.setattr(
        auth_router,
        "verify_firebase_id_token",
        lambda token: {
            "uid": "fb_uid_khoi",
            "email": "khoi@example.com",
            "name": "Anh Khoi",
            "picture": "https://example.com/khoi.png",
            "email_verified": True,
        },
    )
    linked = client.post("/api/auth/google", json={"id_token": "fake-firebase-id-token-456"})
    assert linked.status_code == 200
    assert linked.json()["user"]["auth_provider"] == "both"


def test_protected_route_requires_token():
    assert client.get("/api/dashboard/summary").status_code == 401


def test_summary_with_token():
    token = client.post("/api/auth/demo").json()["access_token"]
    r = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["receipts_count"] == 48


def test_public_preview():
    assert client.get("/api/public/preview").status_code == 200
