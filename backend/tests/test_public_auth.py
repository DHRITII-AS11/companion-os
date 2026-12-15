"""Public registration, verification, login and recovery security tests."""
import uuid
from fastapi.testclient import TestClient
from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.auth_models import PrincipalCredential
from app.models import UserIdentity

def _unlimited_auth_rate_limits(monkeypatch):
    monkeypatch.setattr("app.auth_routes.consume_shared_rate_limit", lambda *args, **kwargs: True)

def _register(client):
    suffix = uuid.uuid4().hex[:10]
    response = client.post("/api/v1/auth/register", json={
        "handle": f"user_{suffix}", "display_name": "Test Account",
        "email": f"{suffix}@example.test", "password": "correct-horse-battery-42",
    })
    assert response.status_code == 202, response.text
    return response.json(), f"user_{suffix}", f"{suffix}@example.test"

def test_public_registration_verification_and_password_login(monkeypatch):
    _unlimited_auth_rate_limits(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    with TestClient(app) as client:
        created, handle, email = _register(client)
        assert created["verification_token"]
        with SessionLocal() as db:
            credential = db.query(PrincipalCredential).filter_by(email=email).one()
            identity = db.get(UserIdentity, credential.user_id)
            assert identity.handle == handle
            assert credential.email_verified_at is None
            assert not credential.password_hash.startswith("correct-horse")
        blocked = client.post("/api/v1/auth/login", json={"identifier": email, "password": "correct-horse-battery-42"})
        assert blocked.status_code == 403
        verified = client.post("/api/v1/auth/verify-email", json={"token": created["verification_token"]})
        assert verified.status_code == 200
        login = client.post("/api/v1/auth/login", json={"identifier": handle, "password": "correct-horse-battery-42"})
        assert login.status_code == 200
        me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
        assert me.status_code == 200 and me.json()["handle"] == handle

def test_public_registration_rejects_duplicate_email_and_handle(monkeypatch):
    _unlimited_auth_rate_limits(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    with TestClient(app) as client:
        _created, handle, email = _register(client)
        duplicate = client.post("/api/v1/auth/register", json={
            "handle": handle, "display_name": "Duplicate", "email": email,
            "password": "another-secure-password-123",
        })
        assert duplicate.status_code == 409

def test_email_action_tokens_are_one_time_and_invalid_tokens_rejected(monkeypatch):
    _unlimited_auth_rate_limits(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    with TestClient(app) as client:
        created, _handle, _email = _register(client)
        token = created["verification_token"]
        assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
        assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 400
        assert client.post("/api/v1/auth/verify-email", json={"token": "x" * 32}).status_code == 400

def test_password_recovery_revokes_previously_issued_principal_tokens(monkeypatch):
    _unlimited_auth_rate_limits(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "principal_token_secret", "R" * 48)
    with TestClient(app) as client:
        created, handle, email = _register(client)
        assert client.post("/api/v1/auth/verify-email", json={"token": created["verification_token"]}).status_code == 200
        old_login = client.post("/api/v1/auth/login", json={"identifier": email, "password": "correct-horse-battery-42"})
        old_token = old_login.json()["access_token"]
        recovery = client.post("/api/v1/auth/password-recovery/request", json={"email": email})
        assert recovery.status_code == 202 and recovery.json()["reset_token"]
        reset = client.post("/api/v1/auth/password-recovery/confirm", json={
            "token": recovery.json()["reset_token"], "new_password": "new-correct-horse-55",
        })
        assert reset.status_code == 200
        assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"identifier": handle, "password": "new-correct-horse-55"}).status_code == 200
        assert client.post("/api/v1/auth/password-recovery/confirm", json={
            "token": recovery.json()["reset_token"], "new_password": "another-correct-horse-66",
        }).status_code == 400

def test_password_recovery_response_does_not_disclose_unknown_email(monkeypatch):
    _unlimited_auth_rate_limits(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    with TestClient(app) as client:
        _created, _handle, known_email = _register(client)
        known = client.post("/api/v1/auth/password-recovery/request", json={"email": known_email})
        unknown = client.post("/api/v1/auth/password-recovery/request", json={"email": "nobody@example.test"})
        assert known.status_code == unknown.status_code == 202
        assert known.json()["message"] == unknown.json()["message"]
