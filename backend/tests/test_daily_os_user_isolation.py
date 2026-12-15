"""Authentication and tenant-isolation regression tests for Daily OS."""
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import ActivityConsent, ActivityEvent, Resource, UserIdentity
from app.security import issue_principal_token

client = TestClient(app)


def provision(handle: str) -> tuple[dict, dict]:
    settings.api_token = "M" * 48
    settings.principal_token_secret = "P" * 48
    response = client.post(
        "/api/v1/auth/principals",
        headers={"Authorization": f"Bearer {settings.api_token}"},
        json={"handle": handle, "display_name": handle.title()},
    )
    assert response.status_code == 201, response.text
    result = response.json()
    return result, {"Authorization": f"Bearer {result['access_token']}"}


def test_principal_provisioning_requires_master_credential_and_issues_scoped_token():
    settings.api_token = "M" * 48
    settings.principal_token_secret = "P" * 48
    denied = client.post("/api/v1/auth/principals", json={"handle": "nope", "display_name": "Nope"})
    assert denied.status_code == 403
    created, headers = provision("alpha")
    assert created["user_id"]
    assert created["token_type"] == "bearer"
    assert client.get("/api/v1/daily-os/profile", headers=headers).status_code == 200


def test_two_principals_have_isolated_daily_os_state_consent_and_deletion():
    _alpha, alpha = provision("alpha")
    _beta, beta = provision("beta")

    assert client.put("/api/v1/daily-os/consent", headers=alpha, json={
        "analytics_enabled": True, "retention_days": 30,
    }).status_code == 200
    assert client.put("/api/v1/daily-os/consent", headers=beta, json={
        "analytics_enabled": False, "retention_days": 365,
    }).status_code == 200

    client.put("/api/v1/daily-os/profile", headers=alpha, json={
        "experience_level": "intermediate", "interests": ["Python"],
        "available_minutes_per_day": 60,
    })
    client.put("/api/v1/daily-os/profile", headers=beta, json={
        "experience_level": "beginner", "interests": ["Rust"],
        "available_minutes_per_day": 30,
    })
    goal = client.post("/api/v1/daily-os/goals", headers=alpha, json={
        "title": "Build a Python compiler", "skill_tags": ["python", "compilers"],
    })
    assert goal.status_code == 200
    assert client.get("/api/v1/daily-os/goals", headers=beta).json() == []
    assert client.get("/api/v1/daily-os/profile", headers=beta).json()["interests"] == ["Rust"]
    assert client.get("/api/v1/daily-os/consent", headers=alpha).json()["retention_days"] == 30
    assert client.get("/api/v1/daily-os/consent", headers=beta).json()["retention_days"] == 365

    accepted = client.post("/api/v1/daily-os/activity", headers=alpha, json={
        "source": "academy", "activity_type": "lesson", "action": "completed",
        "skill_tags": ["python"], "score": 82,
    })
    assert accepted.status_code == 201
    assert len(client.get("/api/v1/daily-os/activity", headers=alpha).json()) == 1
    assert client.get("/api/v1/daily-os/activity", headers=beta).json() == []

    recommendation = client.get("/api/v1/daily-os/next-action", headers=alpha).json()
    feedback_path = f"/api/v1/daily-os/recommendations/{recommendation['recommendation_id']}/feedback"
    assert client.post(feedback_path, headers=beta, json={"feedback": "helpful"}).status_code == 404
    assert client.delete("/api/v1/daily-os/activity", headers=beta).status_code == 200
    assert len(client.get("/api/v1/daily-os/activity", headers=alpha).json()) == 1
    assert client.get("/api/v1/daily-os/consent", headers=alpha).json()["analytics_enabled"] is True

    deleted = client.delete("/api/v1/daily-os/activity", headers=alpha)
    assert deleted.status_code == 200
    assert client.get("/api/v1/daily-os/activity", headers=alpha).json() == []
    assert client.get("/api/v1/daily-os/consent", headers=alpha).json()["analytics_enabled"] is False


def test_inactive_principal_token_is_rejected():
    settings.principal_token_secret = "P" * 48
    with SessionLocal() as db:
        db.add(UserIdentity(id="inactive-user", handle="inactive", display_name="Inactive", is_active=False))
        db.commit()
    token = issue_principal_token("inactive-user")
    response = client.get("/api/v1/daily-os/profile", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_principal_scoped_idempotency_allows_same_key_for_different_owners():
    settings.principal_token_secret = "P" * 48
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="owner-one", handle="owner-one", display_name="One"),
            UserIdentity(id="owner-two", handle="owner-two", display_name="Two"),
        ])
        db.commit()
        db.add_all([
            ActivityConsent(owner_id="owner-one", analytics_enabled=True),
            ActivityConsent(owner_id="owner-two", analytics_enabled=True),
        ])
        db.commit()
    from app.daily_os_intelligence import emit_activity_event
    from datetime import datetime, timezone
    with SessionLocal() as db:
        for owner in ("owner-one", "owner-two"):
            emit_activity_event(
                db, owner_id=owner, source="test", activity_type="quiz",
                action="same-key", outcome="passed", idempotency_key="shared-key",
                occurred_at=datetime.now(timezone.utc),
            )
        db.commit()
        rows = db.scalars(select(ActivityEvent).where(ActivityEvent.idempotency_key == "shared-key")).all()
        assert {row.owner_id for row in rows} == {"owner-one", "owner-two"}
