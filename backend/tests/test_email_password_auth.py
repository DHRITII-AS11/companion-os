"""Email/password registration and login regression tests."""
import secrets

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.auth_models import UserCredential


def test_email_registration_login_and_password_hashing(monkeypatch):
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    email = f"auth-{secrets.token_hex(5)}@example.com"
    password = "correct-horse-battery-12"

    with TestClient(app) as client:
        created = client.post("/api/v1/auth/register", json={"email": email.upper(), "password": password})
        assert created.status_code == 201
        payload = created.json()
        assert payload["email"] == email
        assert payload["token_type"] == "bearer"

        with SessionLocal() as db:
            credential = db.scalar(select(UserCredential).where(UserCredential.email == email))
            assert credential is not None
            assert credential.password_hash != password
            assert credential.password_hash.startswith("pbkdf2_sha256")

        identity = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {payload['access_token']}"})
        assert identity.status_code == 200

        logged_in = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert logged_in.status_code == 200
        assert logged_in.json()["user_id"] == payload["user_id"]


def test_email_login_rejects_wrong_password_and_duplicate_registration(monkeypatch):
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    email = f"duplicate-{secrets.token_hex(5)}@example.com"
    body = {"email": email, "password": "a-long-enough-password"}

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/register", json=body).status_code == 201
        duplicate = client.post("/api/v1/auth/register", json=body)
        assert duplicate.status_code == 409
        wrong_password = client.post("/api/v1/auth/login", json={"email": email, "password": "not-the-password"})
        assert wrong_password.status_code == 401
        assert wrong_password.json()["detail"] == "Invalid email or password"


def test_email_registration_requires_valid_email_and_minimum_password(monkeypatch):
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    with TestClient(app) as client:
        invalid_email = client.post("/api/v1/auth/register", json={
            "email": "not-an-email", "password": "a-long-enough-password",
        })
        short_password = client.post("/api/v1/auth/register", json={
            "email": "valid@example.com", "password": "short",
        })
        assert invalid_email.status_code == 422
        assert short_password.status_code == 422
