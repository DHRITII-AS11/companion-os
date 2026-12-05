"""Privacy and lifecycle tests for Daily OS behavioural evidence."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import ActivityConsent, ActivityConsentHistory, ActivityEvent, Resource
from app.daily_os_intelligence import purge_expired_activity_events

client = TestClient(app)


def test_consent_is_explicit_and_collection_is_blocked_when_disabled():
    with SessionLocal() as db:
        db.delete(db.get(ActivityConsent, 1))
        db.commit()

    consent = client.get("/api/v1/daily-os/consent")
    assert consent.status_code == 200
    assert consent.json()["analytics_enabled"] is False
    assert consent.json()["explicit_consent_required"] is True

    rejected = client.post("/api/v1/daily-os/activity", json={
        "source": "academy", "activity_type": "lesson", "action": "completed",
    })
    assert rejected.status_code == 403


def test_consent_transition_is_audited_and_revocation_stops_collection():
    enabled = client.put("/api/v1/daily-os/consent", json={
        "analytics_enabled": True, "retention_days": 180, "policy_version": "2",
    })
    assert enabled.status_code == 200
    assert enabled.json()["analytics_enabled"] is True

    accepted = client.post("/api/v1/daily-os/activity", json={
        "source": "academy", "activity_type": "lesson", "action": "completed",
    })
    assert accepted.status_code == 201

    disabled = client.put("/api/v1/daily-os/consent", json={
        "analytics_enabled": False, "retention_days": 180, "policy_version": "2",
    })
    assert disabled.status_code == 200
    assert disabled.json()["analytics_enabled"] is False
    assert client.get("/api/v1/daily-os/activity").json() == []
    assert client.post("/api/v1/daily-os/activity", json={
        "source": "academy", "activity_type": "lesson", "action": "completed",
    }).status_code == 403

    with SessionLocal() as db:
        history = db.scalars(select(ActivityConsentHistory)).all()
        assert [row.analytics_enabled for row in history] == [True, False]


def test_delete_activity_removes_normalized_legacy_and_derived_records_and_revokes_consent():
    client.post("/api/v1/daily-os/activity", json={
        "source": "quiz", "activity_type": "quiz", "action": "assessment",
    })
    with SessionLocal() as db:
        db.add(Resource(owner_id="local", resource_type="activity_event", title="legacy", payload={
            "source": "academy", "activity_type": "lesson", "action": "legacy",
            "outcome": "completed", "occurred_at": datetime.now(timezone.utc).isoformat(),
        }))
        db.add(Resource(owner_id="local", resource_type="daily_recommendation", title="derived", payload={}))
        db.commit()

    response = client.delete("/api/v1/daily-os/activity")
    assert response.status_code == 200
    assert response.json()["deleted"] is True
    assert response.json()["normalized_events_deleted"] == 1
    assert response.json()["legacy_events_deleted"] == 1
    assert response.json()["derived_recommendations_deleted"] == 1
    assert response.json()["collection_enabled"] is False

    with SessionLocal() as db:
        assert db.scalars(select(ActivityEvent)).all() == []
        assert db.scalars(select(Resource).where(Resource.resource_type.in_([
            "activity_event", "daily_recommendation"
        ]))).all() == []
    assert client.get("/api/v1/daily-os/activity").json() == []


def test_retention_cleanup_removes_expired_normalized_and_legacy_events_only():
    old = datetime.now(timezone.utc) - timedelta(days=45)
    recent = datetime.now(timezone.utc) - timedelta(days=5)
    with SessionLocal() as db:
        consent = db.get(ActivityConsent, 1)
        consent.retention_days = 30
        db.add_all([
            ActivityEvent(source="quiz", activity_type="quiz", action="old", outcome="passed",
                          skill_tags=[], difficulty="unknown", occurred_at=old, recorded_at=old),
            ActivityEvent(source="quiz", activity_type="quiz", action="recent", outcome="passed",
                          skill_tags=[], difficulty="unknown", occurred_at=recent, recorded_at=recent),
            Resource(owner_id="local", resource_type="activity_event", title="old legacy", payload={
                "occurred_at": old.isoformat(), "source": "quiz",
            }),
            Resource(owner_id="local", resource_type="activity_event", title="recent legacy", payload={
                "occurred_at": recent.isoformat(), "source": "quiz",
            }),
        ])
        db.commit()
        result = purge_expired_activity_events(db)
        assert result == {"deleted_normalized": 1, "deleted_legacy": 1}
        assert [row.action for row in db.scalars(select(ActivityEvent)).all()] == ["recent"]
        assert [row.title for row in db.scalars(select(Resource).where(Resource.resource_type == "activity_event")).all()] == ["recent legacy"]


def test_activity_deletion_is_idempotent_and_keeps_consent_disabled():
    first = client.delete("/api/v1/daily-os/activity")
    second = client.delete("/api/v1/daily-os/activity")
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["normalized_events_deleted"] == 0
    assert second.json()["legacy_events_deleted"] == 0
    assert second.json()["derived_recommendations_deleted"] == 0
    assert second.json()["collection_enabled"] is False
    assert client.get("/api/v1/daily-os/activity").json() == []


def test_retention_cutoff_keeps_event_exactly_on_boundary():
    now = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    boundary = now - timedelta(days=30)
    expired = boundary - timedelta(microseconds=1)
    with SessionLocal() as db:
        consent = db.get(ActivityConsent, 1)
        consent.retention_days = 30
        db.add_all([
            ActivityEvent(source="quiz", activity_type="quiz", action="boundary", outcome="passed",
                          skill_tags=[], difficulty="unknown", occurred_at=boundary, recorded_at=now),
            ActivityEvent(source="quiz", activity_type="quiz", action="expired", outcome="passed",
                          skill_tags=[], difficulty="unknown", occurred_at=expired, recorded_at=now),
        ])
        db.commit()
        result = purge_expired_activity_events(db, now=now)
        assert result["deleted_normalized"] == 1
        remaining = db.scalars(select(ActivityEvent)).all()
        assert [event.action for event in remaining] == ["boundary"]
