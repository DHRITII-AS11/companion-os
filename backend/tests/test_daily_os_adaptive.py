"""Ranking, learner-state and adaptive scheduling regression tests."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import ActivityEvent, Resource

client = TestClient(app)


def test_next_action_exposes_ranked_explainable_workflow_alternatives():
    client.put("/api/v1/daily-os/profile", json={
        "experience_level": "intermediate", "interests": ["Python"],
        "available_minutes_per_day": 90,
    })
    client.post("/api/v1/daily-os/goals", json={
        "title": "Build a Python portfolio project", "priority": "high",
        "skill_tags": ["python"],
    })
    for score in (42, 48, 55):
        client.post("/api/v1/daily-os/activity", json={
            "source": "engineering_arena", "activity_type": "coding_problem",
            "action": "python-assessment", "outcome": "failed",
            "skill_tags": ["python"], "score": score,
        })
    result = client.get("/api/v1/daily-os/next-action")
    assert result.status_code == 200
    body = result.json()
    assert body["action_type"] == "targeted_practice"
    assert body["workflow_target"]["section"] == "Engineering Arena"
    assert body["ranking_method"]
    assert all(item["rank"] > 1 for item in body["alternatives"])


def test_skill_estimation_reports_recency_weighted_estimate_and_evidence_age():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add_all([
            ActivityEvent(owner_id="local", source="quiz", activity_type="quiz",
                          action="older", outcome="failed", skill_tags=["python"],
                          score=40, difficulty="beginner",
                          occurred_at=now - timedelta(days=60), recorded_at=now),
            ActivityEvent(owner_id="local", source="quiz", activity_type="quiz",
                          action="recent", outcome="passed", skill_tags=["python"],
                          score=90, difficulty="intermediate",
                          occurred_at=now - timedelta(days=1), recorded_at=now),
        ])
        db.commit()
    state = client.get("/api/v1/daily-os/learner-state").json()
    skill = state["skills"]["python"]
    assert skill["assessment_count"] == 2
    assert skill["average_assessment_score"] == 65
    assert skill["mastery_estimate"] > skill["average_assessment_score"]
    assert skill["evidence_age_days"] <= 2
    assert skill["confidence"] == "low"
    assert skill["estimation_method"].startswith("45-day")


def test_adaptive_schedule_respects_capacity_prioritizes_goals_and_reschedules_missed_items():
    client.put("/api/v1/daily-os/profile", json={
        "experience_level": "beginner", "interests": ["Python"],
        "available_minutes_per_day": 45, "available_days": [0,1,2,3,4,5,6],
    })
    client.post("/api/v1/daily-os/goals", json={
        "title": "Finish urgent Python project", "priority": "critical",
        "target_date": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
        "skill_tags": ["python"],
    })
    generated = client.post("/api/v1/daily-os/schedule/generate")
    assert generated.status_code == 200, generated.text
    plan = generated.json()
    assert plan["daily_capacity_minutes"] == 45
    assert plan["planned_minutes"] <= plan["available_capacity_minutes"]
    blocks = [block for day in plan["days"] for block in day["blocks"]]
    assert blocks
    first = blocks[0]
    response = client.post(
        f"/api/v1/daily-os/schedule/{plan['schedule_id']}/items/{first['id']}/feedback",
        json={"feedback": "missed"},
    )
    assert response.status_code == 200, response.text
    updated = response.json()["schedule"]
    all_blocks = [(day["date"], block) for day in updated["days"] for block in day["blocks"]]
    moved = [block for date, block in all_blocks if block.get("rescheduled_from")]
    assert moved or updated.get("deferred_items")
    assert all(day["planned_minutes"] <= day["available_minutes"] for day in updated["days"])

    if moved:
        target_day, moved_item = next((date, block) for date, block in all_blocks if block.get("rescheduled_from"))
        completed = client.post(
            f"/api/v1/daily-os/schedule/{plan['schedule_id']}/items/{moved_item['id']}/feedback",
            json={"feedback": "completed"},
        )
        assert completed.status_code == 200, completed.text
        repeated = client.post(
            f"/api/v1/daily-os/schedule/{plan['schedule_id']}/items/{moved_item['id']}/feedback",
            json={"feedback": "completed"},
        )
        assert repeated.status_code == 200
        assert repeated.json().get("idempotent") is True
