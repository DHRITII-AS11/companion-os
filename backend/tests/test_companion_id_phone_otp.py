"""Companion ID, phone OTP registration and account recovery tests."""
import re
import secrets
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.auth_models import UserCredential, AuthOTPChallenge
from app.models import UserIdentity


def _configure(monkeypatch):
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)


def test_phone_registration_verification_and_companion_login(monkeypatch):
    _configure(monkeypatch)
    sent = []
    monkeypatch.setattr("app.auth_routes.deliver_sms", lambda phone, message: sent.append((phone, message)))
    phone = "+9198" + secrets.token_hex(4)[:8]
    password = "correct-horse-battery-2026"
    with TestClient(app) as client:
        started = client.post("/api/v1/auth/register/start", json={"name":"Test Learner","phone":phone,"password":password})
        assert started.status_code == 202
        assert "otp" not in started.json()
        assert len(sent) == 1
        otp = re.search(r"code is ([0-9]{6})", sent[0][1]).group(1)
        verified = client.post("/api/v1/auth/register/verify", json={"challenge_id":started.json()["challenge_id"],"otp":otp})
        assert verified.status_code == 200
        companion_id = verified.json()["companion_id"]
        assert companion_id.startswith("DH-")
        assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {verified.json()['access_token']}"}).status_code == 200
        login = client.post("/api/v1/auth/companion-login", json={"companion_id":companion_id.lower(),"password":password})
        assert login.status_code == 200
        assert login.json()["user_id"] == verified.json()["user_id"]
        with SessionLocal() as db:
            credential = db.get(UserCredential, verified.json()["user_id"])
            assert credential.phone_ciphertext != phone
            assert credential.phone_verified_at is not None
            assert credential.password_hash != password
            assert db.scalar(select(UserIdentity).where(UserIdentity.id == credential.user_id)).is_active


def test_registration_rejects_wrong_otp_and_unverified_login(monkeypatch):
    _configure(monkeypatch)
    monkeypatch.setattr("app.auth_routes.deliver_sms", lambda *_: None)
    with TestClient(app) as client:
        started = client.post("/api/v1/auth/register/start", json={"name":"Pending","phone":"+919876543210","password":"a-long-password-2026"})
        assert started.status_code == 202
        wrong = client.post("/api/v1/auth/register/verify", json={"challenge_id":started.json()["challenge_id"],"otp":"000000"})
        assert wrong.status_code == 400
        with SessionLocal() as db:
            challenge = db.get(AuthOTPChallenge, started.json()["challenge_id"])
            assert challenge.attempts == 1


def test_password_recovery_revokes_existing_sessions(monkeypatch):
    _configure(monkeypatch)
    sent = []
    monkeypatch.setattr("app.auth_routes.deliver_sms", lambda phone, message: sent.append(message))
    with TestClient(app) as client:
        started = client.post("/api/v1/auth/register/start", json={"name":"Recovery User","phone":"+919876543211","password":"original-password-2026"})
        otp = re.search(r"code is ([0-9]{6})", sent[-1]).group(1)
        created = client.post("/api/v1/auth/register/verify", json={"challenge_id":started.json()["challenge_id"],"otp":otp}).json()
        old_token = created["access_token"]
        sent.clear()
        recovery = client.post("/api/v1/auth/password-reset/start", json={"companion_id":created["companion_id"]})
        assert recovery.status_code == 202
        otp = re.search(r"code is ([0-9]{6})", sent[-1]).group(1)
        verified = client.post("/api/v1/auth/password-reset/verify", json={"challenge_id":recovery.json()["challenge_id"],"otp":otp})
        assert verified.status_code == 200
        reset = client.post("/api/v1/auth/password-reset/complete", json={
            "challenge_id":recovery.json()["challenge_id"],"reset_token":verified.json()["reset_token"],
            "new_password":"replacement-password-2026",
        })
        assert reset.status_code == 200 and reset.json()["sessions_revoked"] is True
        assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {old_token}"}).status_code == 401
        login = client.post("/api/v1/auth/companion-login", json={"companion_id":created["companion_id"],"password":"replacement-password-2026"})
        assert login.status_code == 200
