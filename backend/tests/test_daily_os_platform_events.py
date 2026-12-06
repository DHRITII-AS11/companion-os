"""Cross-platform activity instrumentation tests for Daily OS learner evidence."""
from fastapi.testclient import TestClient

from app.main import app


def _lesson_payload():
    return {
        "title": "Python control flow",
        "objectives": ["Explain conditional branching"],
        "prerequisites": ["python-basics"],
        "explanation": "Conditional statements select a branch based on a Boolean expression and allow a program to make decisions.",
        "examples": [{"input": "if score >= 50", "output": "pass"}],
        "practice_questions": [{"question": "What happens when the condition is false?"}],
        "hints": ["Evaluate the Boolean expression first."],
        "references": [],
        "difficulty": "beginner",
        "estimated_minutes": 20,
    }


def test_academy_lesson_completion_emits_one_privacy_minimized_event():
    with TestClient(app) as client:
        course = client.post("/api/v1/academy/courses", json={"title": "Python Foundations", "tags": ["python"]}).json()
        lesson = client.post(
            f"/api/v1/academy/courses/{course['id']}/lessons",
            json=_lesson_payload(),
        ).json()
        path = f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/complete"
        body = {"reflection": "I can explain how a conditional expression selects the correct branch in a small program.", "confidence": 3}

        first = client.post(path, json=body)
        second = client.post(path, json=body)
        assert first.status_code == second.status_code == 200

        events = client.get("/api/v1/daily-os/activity?days=30&limit=100").json()
        lesson_events = [event for event in events if event.get("action") == "lesson_completed"]
        assert len(lesson_events) == 1
        event = lesson_events[0]
        assert event["source"] == "academy"
        assert event["activity_type"] == "lesson"
        assert event["outcome"] == "completed"
        assert "python-basics" in event["skill_tags"]
        assert "reflection" not in event
        assert "explanation" not in event


def test_project_forge_artifact_creation_emits_project_participation():
    with TestClient(app) as client:
        project = client.post("/api/v4/academy/projects", json={
            "title": "Python Practice Tracker",
            "objective": "Build a small application to record and review programming practice.",
            "requirements": ["Create entries", "Review progress"],
            "tech_stack": ["Python"],
        })
        assert project.status_code == 200
        project_id = project.json()["id"]

        artifact = client.post(f"/api/v4/academy/projects/{project_id}/artifacts", json={
            "path": "README.md",
            "kind": "readme",
            "language": "markdown",
            "content": "# Practice Tracker\n\nA small project for deliberate programming practice.",
        })
        assert artifact.status_code == 200

        events = client.get("/api/v1/daily-os/activity?days=30&limit=100").json()
        project_events = [event for event in events if event.get("action") == "project_artifact_created"]
        assert len(project_events) == 1
        assert project_events[0]["source"] == "project_forge"
        assert project_events[0]["outcome"] == "submitted"
        assert "content" not in project_events[0]


def test_activity_event_capture_is_visible_in_learner_state():
    with TestClient(app) as client:
        profile = client.put("/api/v1/daily-os/profile", json={
            "experience_level": "beginner",
            "interests": ["Python"],
            "available_minutes_per_day": 90,
        })
        assert profile.status_code == 200

        course = client.post("/api/v1/academy/courses", json={"title": "Python Evidence Course"}).json()
        lesson = client.post(
            f"/api/v1/academy/courses/{course['id']}/lessons",
            json=_lesson_payload(),
        ).json()
        client.post(
            f"/api/v1/academy/courses/{course['id']}/lessons/{lesson['id']}/complete",
            json={"reflection": "I can describe the conditional flow and choose the expected branch for a Boolean condition.", "confidence": 4},
        )

        state = client.get("/api/v1/daily-os/learner-state")
        assert state.status_code == 200
        assert state.json()["event_count"] == 1
        assert state.json()["activity_by_source"]["academy"] == 1
        assert state.json()["skills"]["python-basics"]["attempts"] == 1


def test_activity_feed_merges_legacy_and_normalized_by_event_time():
    from datetime import datetime, timedelta, timezone
    from app.db import SessionLocal
    from app.models import ActivityEvent, Resource

    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        # Insert old legacy rows last to prove row ID is not a reliable time order.
        db.add(Resource(owner_id="local", resource_type="activity_event", title="newest legacy", payload={
            "source": "academy", "activity_type": "lesson", "action": "legacy_newest",
            "outcome": "completed", "occurred_at": (now - timedelta(minutes=1)).isoformat(),
        }))
        db.add(Resource(owner_id="local", resource_type="activity_event", title="older legacy", payload={
            "source": "academy", "activity_type": "lesson", "action": "legacy_older",
            "outcome": "completed", "occurred_at": (now - timedelta(days=2)).isoformat(),
        }))
        db.add(ActivityEvent(
            source="quiz", activity_type="quiz", action="normalized_middle",
            outcome="passed", skill_tags=[], difficulty="unknown",
            occurred_at=now - timedelta(minutes=2), recorded_at=now,
        ))
        db.commit()

    response = TestClient(app).get("/api/v1/daily-os/activity?days=30&limit=2")
    assert response.status_code == 200
    actions = [event["action"] for event in response.json()]
    assert actions == ["legacy_newest", "normalized_middle"]


def test_activity_emitter_rejects_invalid_evidence_and_enforces_idempotency():
    import pytest
    from sqlalchemy.exc import IntegrityError
    from app.db import SessionLocal
    from app.daily_os_intelligence import emit_activity_event

    with SessionLocal() as db:
        with pytest.raises(ValueError, match="timezone-aware"):
            emit_activity_event(db, source="test", activity_type="assessment", action="bad_time",
                                outcome="passed", occurred_at=__import__("datetime").datetime(2026, 1, 1))
        with pytest.raises(ValueError, match="score"):
            emit_activity_event(db, source="test", activity_type="assessment", action="bad_score",
                                outcome="passed", score=101)
        with pytest.raises(ValueError, match="duration_seconds"):
            emit_activity_event(db, source="test", activity_type="assessment", action="bad_duration",
                                outcome="passed", duration_seconds=-1)

        kwargs = dict(source="test", activity_type="assessment", action="attempt",
                      outcome="passed", idempotency_key="test:stable-attempt")
        emit_activity_event(db, **kwargs)
        db.commit()
        with pytest.raises(IntegrityError):
            emit_activity_event(db, **kwargs)
        db.rollback()
