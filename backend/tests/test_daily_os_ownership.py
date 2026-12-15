"""Cross-principal isolation tests for Daily OS APIs and lifecycle controls."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import ActivityConsent, ActivityEvent, Resource, UserIdentity
from app.security import require_local_access

client = TestClient(app)


def _principal(user_id: str):
    return {"user_id": user_id, "handle": user_id, "display_name": user_id, "legacy_local": False}


def _as(user_id: str):
    app.dependency_overrides[require_local_access] = lambda: _principal(user_id)


def test_profiles_goals_activity_and_recommendations_are_isolated():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alice", handle="alice", display_name="Alice"),
            UserIdentity(id="bob", handle="bob", display_name="Bob"),
        ])
        db.commit()
        db.add_all([
            ActivityConsent(owner_id="alice", analytics_enabled=True, retention_days=30),
            ActivityConsent(owner_id="bob", analytics_enabled=True, retention_days=90),
        ])
        db.commit()
    try:
        _as("alice")
        assert client.put("/api/v1/daily-os/profile", json={"display_name": "Alice profile"}).status_code == 200
        goal = client.post("/api/v1/daily-os/goals", json={"title": "Learn Python"}).json()
        event = client.post("/api/v1/daily-os/activity", json={
            "source": "academy", "activity_type": "lesson", "action": "completed",
            "skill_tags": ["python"], "score": 45,
        })
        assert event.status_code == 201
        recommendation = client.get("/api/v1/daily-os/next-action").json()
        recommendation_id = recommendation["recommendation_id"]

        _as("bob")
        assert client.get("/api/v1/daily-os/profile").json()["configured"] is False
        assert client.get("/api/v1/daily-os/goals").json() == []
        assert client.get("/api/v1/daily-os/activity").json() == []
        assert client.get("/api/v1/daily-os/consent").json()["retention_days"] == 90
        assert client.post(
            f"/api/v1/daily-os/recommendations/{recommendation_id}/feedback",
            json={"feedback": "helpful"},
        ).status_code == 404

        _as("alice")
        assert client.get("/api/v1/daily-os/goals").json()[0]["id"] == goal["id"]
        assert len(client.get("/api/v1/daily-os/activity").json()) == 1
        assert client.post(
            f"/api/v1/daily-os/recommendations/{recommendation_id}/feedback",
            json={"feedback": "helpful"},
        ).status_code == 200
    finally:
        app.dependency_overrides.pop(require_local_access, None)


def test_consent_revocation_and_deletion_only_affect_requesting_principal():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alice", handle="alice", display_name="Alice"),
            UserIdentity(id="bob", handle="bob", display_name="Bob"),
        ])
        db.commit()
        db.add_all([
            ActivityConsent(owner_id="alice", analytics_enabled=True, retention_days=30),
            ActivityConsent(owner_id="bob", analytics_enabled=True, retention_days=90),
            ActivityEvent(owner_id="alice", source="quiz", activity_type="quiz", action="alice",
                          outcome="passed", skill_tags=[], difficulty="unknown",
                          occurred_at=datetime.now(timezone.utc)),
            ActivityEvent(owner_id="bob", source="quiz", activity_type="quiz", action="bob",
                          outcome="passed", skill_tags=[], difficulty="unknown",
                          occurred_at=datetime.now(timezone.utc)),
            Resource(owner_id="alice", resource_type="daily_recommendation", title="Alice rec", payload={}),
            Resource(owner_id="bob", resource_type="daily_recommendation", title="Bob rec", payload={}),
        ])
        db.commit()
    try:
        _as("alice")
        deleted = client.delete("/api/v1/daily-os/activity")
        assert deleted.status_code == 200
        assert deleted.json()["normalized_events_deleted"] == 1
        assert deleted.json()["derived_recommendations_deleted"] == 1
        assert client.get("/api/v1/daily-os/consent").json()["analytics_enabled"] is False

        _as("bob")
        assert client.get("/api/v1/daily-os/consent").json()["analytics_enabled"] is True
        assert [row["action"] for row in client.get("/api/v1/daily-os/activity").json()] == ["bob"]
        with SessionLocal() as db:
            assert db.scalar(select(ActivityEvent).where(ActivityEvent.owner_id == "alice")) is None
            assert db.scalar(select(ActivityEvent).where(ActivityEvent.owner_id == "bob")) is not None
            assert db.scalar(select(Resource).where(Resource.owner_id == "bob", Resource.resource_type == "daily_recommendation")) is not None
    finally:
        app.dependency_overrides.pop(require_local_access, None)


def test_retention_uses_each_principals_own_policy():
    old = datetime.now(timezone.utc) - timedelta(days=45)
    recent = datetime.now(timezone.utc) - timedelta(days=5)
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alice", handle="alice", display_name="Alice"),
            UserIdentity(id="bob", handle="bob", display_name="Bob"),
        ])
        db.commit()
        db.add_all([
            ActivityConsent(owner_id="alice", analytics_enabled=True, retention_days=30),
            ActivityConsent(owner_id="bob", analytics_enabled=True, retention_days=90),
            ActivityEvent(owner_id="alice", source="quiz", activity_type="quiz", action="expired",
                          outcome="passed", skill_tags=[], difficulty="unknown", occurred_at=old),
            ActivityEvent(owner_id="bob", source="quiz", activity_type="quiz", action="retained",
                          outcome="passed", skill_tags=[], difficulty="unknown", occurred_at=old),
            ActivityEvent(owner_id="alice", source="quiz", activity_type="quiz", action="recent",
                          outcome="passed", skill_tags=[], difficulty="unknown", occurred_at=recent),
        ])
        db.commit()
    from app.daily_os_intelligence import purge_expired_activity_events
    with SessionLocal() as db:
        result = purge_expired_activity_events(db)
        assert result["deleted_normalized"] == 1
        assert {row.action for row in db.scalars(select(ActivityEvent)).all()} == {"retained", "recent"}


def test_idempotency_keys_are_unique_per_principal_not_globally():
    from sqlalchemy.exc import IntegrityError
    from app.daily_os_intelligence import emit_activity_event

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alice", handle="alice", display_name="Alice"),
            UserIdentity(id="bob", handle="bob", display_name="Bob"),
        ])
        db.commit()
        db.add_all([
            ActivityConsent(owner_id="alice", analytics_enabled=True, retention_days=30),
            ActivityConsent(owner_id="bob", analytics_enabled=True, retention_days=30),
        ])
        db.commit()
        emit_activity_event(db, owner_id="alice", source="academy", activity_type="lesson",
                            action="completed", outcome="completed", idempotency_key="lesson:1")
        emit_activity_event(db, owner_id="bob", source="academy", activity_type="lesson",
                            action="completed", outcome="completed", idempotency_key="lesson:1")
        db.commit()
        with pytest.raises(IntegrityError):
            emit_activity_event(db, owner_id="alice", source="academy", activity_type="lesson",
                                action="completed", outcome="completed", idempotency_key="lesson:1")
        db.rollback()


def test_adaptive_schedule_is_owner_scoped_and_missed_work_reschedules():
    with SessionLocal() as db:
        db.add_all([UserIdentity(id="alice", handle="alice", display_name="Alice"), UserIdentity(id="bob", handle="bob", display_name="Bob")])
        db.commit()
    _as("alice")
    try:
        profile = client.put("/api/v1/daily-os/profile", json={
            "display_name": "Alice", "available_minutes_per_day": 60,
            "available_days": [0, 1, 2, 3, 4, 5, 6],
        })
        assert profile.status_code == 200
        client.post("/api/v1/daily-os/goals", json={"title": "Build a Python project", "skill_tags": ["python"]})
        generated = client.post("/api/v1/daily-os/schedule/generate")
        assert generated.status_code == 200
        schedule = generated.json()
        assert schedule["configured"] is True
        first_block = next(block for day in schedule["days"] for block in day["blocks"])
        feedback = client.post(
            f"/api/v1/daily-os/schedule/{schedule['schedule_id']}/items/{first_block['id']}/feedback",
            json={"feedback": "missed"},
        )
        assert feedback.status_code == 200
        assert any(block.get("rescheduled_from") for day in feedback.json()["schedule"]["days"] for block in day["blocks"])

        _as("bob")
        assert client.get("/api/v1/daily-os/schedule").json()["configured"] is False
    finally:
        app.dependency_overrides.pop(require_local_access, None)


def test_recommendation_feedback_evaluation_is_principal_scoped():
    with SessionLocal() as db:
        db.add_all([UserIdentity(id="alice", handle="alice", display_name="Alice"), UserIdentity(id="bob", handle="bob", display_name="Bob")])
        db.commit()
    _as("alice")
    try:
        recommendation = client.get("/api/v1/daily-os/next-action").json()
        response = client.post(
            f"/api/v1/daily-os/recommendations/{recommendation['recommendation_id']}/feedback",
            json={"feedback": "helpful"},
        )
        assert response.status_code == 200
        evaluation = client.get("/api/v1/daily-os/recommendations/evaluation").json()
        assert evaluation["feedback_count"] == 1
        assert evaluation["helpful_rate"] == 1.0
        _as("bob")
        assert client.get("/api/v1/daily-os/recommendations/evaluation").json()["feedback_count"] == 0
    finally:
        app.dependency_overrides.pop(require_local_access, None)
