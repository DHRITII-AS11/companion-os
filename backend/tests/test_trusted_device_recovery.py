"""Focused regression tests for trusted-device authentication throttling."""
from fastapi.testclient import TestClient
from app.config import settings
from app.main import app
from app import trusted_device_routes


def test_identity_login_rate_limit_is_enforced_before_lookup(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    monkeypatch.setattr(trusted_device_routes, "consume_shared_rate_limit", lambda *args: False)

    with TestClient(app) as client:
        response = client.post("/api/v1/identity/login", json={
            "companion_id": "COS-NOT-FOUND",
            "password": "x",
        })
    assert response.status_code == 429
