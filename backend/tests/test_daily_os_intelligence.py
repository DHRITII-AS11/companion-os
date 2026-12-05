from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_profile_goal_and_next_action_setup_flow():
    profile = client.put("/api/v1/daily-os/profile", json={
        "display_name": "Learner",
        "experience_level": "beginner",
        "interests": ["Python", "Problem Solving"],
        "preferred_learning_modes": ["practice", "project"],
        "available_minutes_per_day": 120,
        "available_days": [0, 1, 2, 3, 4, 5, 6],
    })
    assert profile.status_code == 200
    assert profile.json()["configured"] is True

    first = client.get("/api/v1/daily-os/next-action")
    assert first.status_code == 200
    assert first.json()["action_type"] == "define_goal"

    goal = client.post("/api/v1/daily-os/goals", json={
        "title": "Become comfortable with Python",
        "description": "Learn fundamentals and build small programs.",
        "priority": "high",
        "skill_tags": ["python", "control-flow"],
    })
    assert goal.status_code == 200

    next_action = client.get("/api/v1/daily-os/next-action")
    assert next_action.status_code == 200
    assert next_action.json()["action_type"] == "baseline_diagnostic"


def test_activity_events_update_learner_state_without_inflating_mastery():
    for score in (45, 55):
        response = client.post("/api/v1/daily-os/activity", json={
            "source": "quiz",
            "activity_type": "quiz",
            "action": "python-control-flow-assessment",
            "outcome": "failed",
            "skill_tags": ["python-control-flow"],
            "duration_seconds": 600,
            "score": score,
            "difficulty": "beginner",
        })
        assert response.status_code == 201

    state = client.get("/api/v1/daily-os/learner-state")
    assert state.status_code == 200
    skill = state.json()["skills"]["python-control-flow"]
    assert skill["average_assessment_score"] == 50
    assert skill["mastery_status"] == "developing"
    assert skill["confidence"] == "low"
    assert state.json()["minutes_recorded"] == 20


def test_repeated_low_assessment_scores_create_targeted_recommendation():
    client.put("/api/v1/daily-os/profile", json={"interests": ["Python"]})
    client.post("/api/v1/daily-os/goals", json={"title": "Learn Python", "skill_tags": ["python"]})
    for score in (40, 50, 55):
        client.post("/api/v1/daily-os/activity", json={
            "source": "engineering_arena",
            "activity_type": "coding_problem",
            "action": "control-flow-check",
            "outcome": "failed",
            "skill_tags": ["control-flow"],
            "score": score,
        })

    recommendation = client.get("/api/v1/daily-os/next-action")
    assert recommendation.status_code == 200
    assert recommendation.json()["action_type"] == "targeted_practice"
    assert recommendation.json()["skill_tags"] == ["control-flow"]


def test_recommendation_feedback_is_persisted():
    recommendation = client.get("/api/v1/daily-os/next-action").json()
    response = client.post(
        f"/api/v1/daily-os/recommendations/{recommendation['recommendation_id']}/feedback",
        json={"feedback": "not_relevant", "note": "I changed my learning direction."},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "dismissed"


def test_activity_rejects_naive_timestamps_and_out_of_range_scores():
    naive = client.post("/api/v1/daily-os/activity", json={
        "source": "academy", "activity_type": "lesson", "action": "completed",
        "occurred_at": "2026-12-05T10:00:00",
    })
    assert naive.status_code == 422
    invalid_score = client.post("/api/v1/daily-os/activity", json={
        "source": "quiz", "activity_type": "quiz", "action": "assessment",
        "score": 120,
    })
    assert invalid_score.status_code == 422



def test_activity_is_written_to_normalized_indexed_event_store():
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import ActivityEvent

    response = client.post("/api/v1/daily-os/activity", json={
        "source": "quiz",
        "activity_type": "quiz",
        "action": "python-baseline",
        "outcome": "passed",
        "skill_tags": ["python-basics"],
        "score": 88,
        "difficulty": "beginner",
    })
    assert response.status_code == 201
    with SessionLocal() as db:
        row = db.scalar(select(ActivityEvent).where(ActivityEvent.id == response.json()["id"]))
        assert row is not None
        assert row.source == "quiz"
        assert row.skill_tags == ["python-basics"]
        assert row.score == 88
        assert row.schema_version == 1


def test_activity_event_emitter_supports_database_enforced_idempotency():
    from sqlalchemy.exc import IntegrityError
    from app.daily_os_intelligence import emit_activity_event
    from app.db import SessionLocal

    with SessionLocal() as db:
        emit_activity_event(
            db, source="academy", activity_type="lesson",
            action="lesson_completed", outcome="completed",
            evidence_ref="lesson:42:v1", idempotency_key="academy:lesson:42:v1",
        )
        db.commit()
    with SessionLocal() as db:
        emit_activity_event(
            db, source="academy", activity_type="lesson",
            action="lesson_completed", outcome="completed",
            evidence_ref="lesson:42:v1", idempotency_key="academy:lesson:42:v1",
        )
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
        else:
            raise AssertionError("duplicate idempotency key must be rejected by the database")
