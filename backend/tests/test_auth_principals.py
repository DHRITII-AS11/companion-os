"""Principal provisioning and active-identity authentication tests."""
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import UserIdentity

client = TestClient(app)


def test_provisioned_principal_token_authenticates_and_inactive_identity_is_rejected(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    provisioned = client.post(
        "/api/v1/auth/principals",
        headers={"Authorization": f"Bearer {'M' * 48}"},
        json={"handle": "new-learner", "display_name": "New Learner"},
    )
    assert provisioned.status_code == 201
    payload = provisioned.json()
    assert payload["token_type"] == "bearer"
    token = payload["access_token"]

    identity = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert identity.status_code == 200
    assert identity.json()["user_id"] == payload["user_id"]
    assert identity.json()["handle"] == "new-learner"
    assert identity.json()["display_name"] == "New Learner"

    profile = client.get("/api/v1/daily-os/profile", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["configured"] is False

    with SessionLocal() as db:
        identity = db.scalar(select(UserIdentity).where(UserIdentity.id == payload["user_id"]))
        identity.is_active = False
        db.commit()

    rejected = client.get("/api/v1/daily-os/profile", headers={"Authorization": f"Bearer {token}"})
    assert rejected.status_code == 401


def test_principal_provisioning_requires_master_credential(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    response = client.post("/api/v1/auth/principals", json={
        "handle": "blocked-user", "display_name": "Blocked User",
    })
    assert response.status_code == 403
