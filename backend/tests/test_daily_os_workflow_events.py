"""End-to-end activity instrumentation for focus, creator and mission workflows."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_creator_draft_revisions_and_editorial_transitions_emit_minimal_events():
    draft = client.post("/api/v1/productivity/creator/drafts", json={
        "title": "Python learning note", "platform": "Blog",
        "body": "A practical note about Python control flow and debugging.",
        "audience": "beginner developers",
    })
    assert draft.status_code == 200, draft.text
    draft_id = draft.json()["id"]

    updated = client.patch(f"/api/v1/productivity/creator/drafts/{draft_id}", json={
        "body": "A revised practical note about Python control flow, debugging and readable tests.",
    })
    assert updated.status_code == 200, updated.text

    review = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={
        "state": "review", "notes": "Ready for editorial review.",
    })
    assert review.status_code == 200, review.text
    ready = client.post(f"/api/v1/productivity/creator/drafts/{draft_id}/transition", json={
        "state": "ready", "notes": "Reviewed for clarity and accuracy.",
    })
    assert ready.status_code == 200, ready.text

    events = client.get("/api/v1/daily-os/activity?days=30&limit=100").json()
    actions = {event["action"] for event in events}
    assert {"creator_draft_created", "creator_draft_revision_saved", "creator_draft_review", "creator_draft_ready"} <= actions
    assert all(event["source"] == "creative_zone" for event in events if event["action"].startswith("creator_draft_"))
    assert all("body" not in event and "content" not in event for event in events)


def test_mission_lifecycle_emits_activity_and_is_visible_to_learner_state():
    created = client.post("/api/v1/missions", json={
        "title": "Build a study workflow",
        "objective": "Plan a small, testable workflow for deliberate Python practice.",
        "mode": "guided",
    })
    assert created.status_code == 200, created.text
    mission_id = created.json()["id"]

    executed = client.post(f"/api/v1/missions/{mission_id}/run")
    assert executed.status_code == 200, executed.text

    events = client.get("/api/v1/daily-os/activity?days=30&limit=100").json()
    actions = {event["action"] for event in events}
    assert "mission_created" in actions
    if executed.json()["status"] == "completed":
        assert "mission_completed" in actions
    assert client.get("/api/v1/daily-os/learner-state").json()["activity_by_source"]["companion"] >= 1


def test_focus_session_start_and_completion_are_distinct_evidence_signals():
    started = client.post("/api/v1/daily-os/activity", json={
        "source": "daily_os", "activity_type": "focus_session",
        "action": "focus_session_started", "outcome": "started",
    })
    assert started.status_code == 201, started.text
    completed = client.post("/api/v1/daily-os/activity", json={
        "source": "daily_os", "activity_type": "focus_session",
        "action": "focus_session_completed", "outcome": "completed",
        "duration_seconds": 1500, "skill_tags": ["python"],
    })
    assert completed.status_code == 201, completed.text

    events = client.get("/api/v1/daily-os/activity?days=30&limit=100").json()
    focus = [event for event in events if event["activity_type"] == "focus_session"]
    assert [event["outcome"] for event in focus[:2]] == ["completed", "started"]
    assert "1500" not in str(focus[1].get("content", ""))
