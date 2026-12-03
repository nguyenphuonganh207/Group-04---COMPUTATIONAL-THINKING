import time

from fastapi.testclient import TestClient

from app import google_auth
from app.database import init_db
from app.main import app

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


def test_auth_providers_reflects_google_client_id(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    r_off = client.get("/api/auth/providers")
    assert r_off.status_code == 200
    assert r_off.json()["google_enabled"] is False
    assert r_off.json()["google_client_id"] is None

    monkeypatch.setenv("GOOGLE_CLIENT_ID", "smart-receipt.apps.googleusercontent.com")
    r_on = client.get("/api/auth/providers")
    assert r_on.status_code == 200
    assert r_on.json()["google_enabled"] is True
    assert r_on.json()["google_client_id"] == "smart-receipt.apps.googleusercontent.com"


def test_google_direct_signup_account_linking_and_validation(monkeypatch):
    client_id = "smart-receipt.apps.googleusercontent.com"

    # 0. Missing GOOGLE_CLIENT_ID -> 503
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    assert client.post("/api/auth/google", json={"credential": "any-token"}).status_code == 503

    monkeypatch.setenv("GOOGLE_CLIENT_ID", client_id)

    # 1. Pure Google Sign-Up (new email, no Firebase)
    monkeypatch.setattr(
        google_auth,
        "_fetch_tokeninfo",
        lambda credential, timeout=5.0: {
            "sub": "google_sub_1",
            "aud": client_id,
            "iss": "https://accounts.google.com",
            "email": "google.user@example.com",
            "name": "Google User",
            "picture": "https://example.com/avatar.png",
            "email_verified": "true",
            "exp": str(int(time.time()) + 3600),
        },
    )
    r = client.post("/api/auth/google", json={"credential": "fake-google-id-token-123"})
    assert r.status_code == 200
    data = r.json()
    assert data["user"]["auth_provider"] == "google"
    assert data["user"]["avatar_url"] == "https://example.com/avatar.png"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "google.user@example.com"

    # Google-only user cannot login with empty/wrong local password
    local_try = client.post(
        "/api/auth/login", json={"email": "google.user@example.com", "password": "anypassword"}
    )
    assert local_try.status_code == 401

    # 2. Existing local user signs in with Google -> links account (auth_provider='both')
    monkeypatch.setattr(
        google_auth,
        "_fetch_tokeninfo",
        lambda credential, timeout=5.0: {
            "sub": "google_sub_khoi",
            "aud": client_id,
            "iss": "https://accounts.google.com",
            "email": "khoi@example.com",
            "name": "Anh Khoi",
            "picture": "https://example.com/khoi.png",
            "email_verified": "true",
            "exp": str(int(time.time()) + 3600),
        },
    )
    linked = client.post("/api/auth/google", json={"credential": "fake-google-id-token-456"})
    assert linked.status_code == 200
    assert linked.json()["user"]["auth_provider"] == "both"

    # 3. Wrong audience -> 401
    monkeypatch.setattr(
        google_auth,
        "_fetch_tokeninfo",
        lambda credential, timeout=5.0: {
            "sub": "google_sub_bad",
            "aud": "other-app.apps.googleusercontent.com",
            "iss": "https://accounts.google.com",
            "email": "bad@example.com",
            "email_verified": "true",
            "exp": str(int(time.time()) + 3600),
        },
    )
    assert client.post("/api/auth/google", json={"credential": "bad-aud"}).status_code == 401


def test_protected_route_requires_token():
    assert client.get("/api/dashboard/summary").status_code == 401


def test_summary_with_token():
    token = client.post("/api/auth/demo").json()["access_token"]
    ws_summary = client.get("/api/receipts/workspace").json()["summary"]
    r = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert body["receipts_count"] == ws_summary["total_receipts"]
    assert body["total_spent_cents"] == ws_summary["total_spent_cents"]
    assert body["budget_left_cents"] == ws_summary["budget_left_cents"]


def test_public_preview():
    assert client.get("/api/public/preview").status_code == 200

