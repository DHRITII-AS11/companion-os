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


def test_principal_provisioning_rejects_blank_display_name(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    response = client.post(
        "/api/v1/auth/principals",
        headers={"Authorization": f"Bearer {'M' * 48}"},
        json={"handle": "blank-name", "display_name": "   "},
    )
    assert response.status_code == 422


def test_token_rotation_rejects_reused_master_and_signing_secrets(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "S" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    response = client.post(
        "/api/v1/auth/tokens/rotate",
        headers={"Authorization": f"Bearer {'S' * 48}"},
        json={"handle": "local"},
    )
    assert response.status_code == 503
    assert "distinct" in response.json()["detail"].lower()


def test_token_rotation_revokes_previous_token(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    from app.security import issue_principal_token
    old_token = issue_principal_token("local")
    response = client.post(
        "/api/v1/auth/tokens/rotate",
        headers={"Authorization": f"Bearer {'M' * 48}"},
        json={"handle": "local"},
    )
    assert response.status_code == 200
    new_token = response.json()["access_token"]
    assert new_token != old_token
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {old_token}"}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_principal_provisioning_rolls_back_identity_when_academy_seed_fails(monkeypatch):
    from sqlalchemy import select
    from app.models import Resource
    import app.academy as academy
    import app.auth_routes as auth_routes
    monkeypatch.setattr(auth_routes.secrets, "token_urlsafe", lambda _size: "atomic-failed-principal-id")

    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)

    def fail_seed(*args, **kwargs):
        raise RuntimeError("simulated curriculum seed failure")

    monkeypatch.setattr(academy, "seed_academy", fail_seed)
    isolated_client = TestClient(app, raise_server_exceptions=False)
    response = isolated_client.post(
        "/api/v1/auth/principals",
        headers={"Authorization": f"Bearer {'M' * 48}"},
        json={"handle": "atomic-provision-failure", "display_name": "Atomic Provision Failure"},
    )
    assert response.status_code == 500

    with SessionLocal() as db:
        assert db.scalar(select(UserIdentity).where(UserIdentity.handle == "atomic-provision-failure")) is None
        assert db.scalars(select(Resource).where(Resource.owner_id == "atomic-failed-principal-id")).all() == []


def test_master_principal_administration_lists_accounts_and_revokes_disabled_sessions(monkeypatch):
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "S" * 48)
    master = {"Authorization": f"Bearer {'M' * 48}"}
    with TestClient(app) as admin:
        created = admin.post("/api/v1/auth/principals", headers=master, json={
            "handle": "admin-managed-learner", "display_name": "Managed Learner",
        })
        assert created.status_code == 201
        token = created.json()["access_token"]
        listed = admin.get("/api/v1/auth/principals", headers=master)
        assert listed.status_code == 200
        account = next(row for row in listed.json() if row["handle"] == "admin-managed-learner")
        assert account["is_active"] is True
        disabled = admin.patch("/api/v1/auth/principals/admin-managed-learner/status",
                               headers=master, json={"is_active": False})
        assert disabled.status_code == 200 and disabled.json()["sessions_revoked"] is True
        assert admin.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401
        enabled = admin.patch("/api/v1/auth/principals/admin-managed-learner/status",
                              headers=master, json={"is_active": True})
        assert enabled.status_code == 200 and enabled.json()["token_version"] > account["token_version"]
        protected = admin.patch("/api/v1/auth/principals/local/status", headers=master, json={"is_active": False})
        assert protected.status_code == 409
        assert admin.get("/api/v1/security/admin-audit").status_code == 403
        audit = admin.get("/api/v1/security/admin-audit", headers=master)
        assert audit.status_code == 200
        assert any(row["route"] == "/api/v1/auth/principals" and row["owner_id"] is None
                   for row in audit.json())


def test_expired_principal_token_can_be_recovered_by_master_rotation(monkeypatch):
    """An expired bearer is rejected; master recovery issues a fresh usable session."""
    import app.security as security

    clock = {"now": 1_800_000_000}
    monkeypatch.setattr(security.time, "time", lambda: clock["now"])
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    monkeypatch.setattr(settings, "principal_token_secret", "P" * 48)
    expired_token = security.issue_principal_token("local", ttl_seconds=60)

    clock["now"] += 61
    expired = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert expired.status_code == 401

    recovered = client.post(
        "/api/v1/auth/tokens/rotate",
        headers={"Authorization": f"Bearer {'M' * 48}"},
        json={"handle": "local"},
    )
    assert recovered.status_code == 200
    fresh_token = recovered.json()["access_token"]
    assert fresh_token != expired_token
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {fresh_token}"},
    ).status_code == 200
