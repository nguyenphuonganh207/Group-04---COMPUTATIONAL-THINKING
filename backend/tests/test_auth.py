from fastapi.testclient import TestClient

from app.main import app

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


def test_protected_route_requires_token():
    assert client.get("/api/dashboard/summary").status_code == 401


def test_summary_with_token():
    token = client.post("/api/auth/demo").json()["access_token"]
    r = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["receipts_count"] == 48


def test_public_preview():
    assert client.get("/api/public/preview").status_code == 200
