"""Regression coverage for persisted landing task recovery."""
from datetime import datetime, timedelta, timezone
import uuid

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Resource, UserIdentity
from app.landing.orchestration.store import TASK_TYPE
from app.landing.orchestration import worker


def test_recovery_reclaims_only_stale_planning_tasks(monkeypatch):
    owner = "landing-recovery-owner"
    stale_task_id = str(uuid.uuid4())
    fresh_task_id = str(uuid.uuid4())
    conversation_id = str(uuid.uuid4())
    calls = []
    monkeypatch.setattr(worker, "_process_task", lambda actor_id, task_id: calls.append((actor_id, task_id)))

    with SessionLocal() as db:
        if db.get(UserIdentity, owner) is None:
            db.add(UserIdentity(id=owner, handle=owner, display_name="Recovery"))
            db.commit()
        stale = Resource(
            owner_id=owner, resource_type=TASK_TYPE, title="stale",
            status="planning", updated_at=datetime.now(timezone.utc) - timedelta(minutes=10),
            payload={
                "task_id": stale_task_id, "conversation_id": conversation_id,
                "status_version": 2, "events": [], "created_at": "2026-12-15T00:00:00+00:00",
                "updated_at": "2026-12-15T00:00:00+00:00",
            },
        )
        fresh = Resource(
            owner_id=owner, resource_type=TASK_TYPE, title="fresh",
            status="planning", updated_at=datetime.now(timezone.utc),
            payload={
                "task_id": fresh_task_id, "conversation_id": conversation_id,
                "status_version": 2, "events:": [], "created_at": "2026-12-15T00:00:00+00:00",
                "updated_at": "2026-12-15T00:00:00+00:00",
            },
        )
        db.add_all([stale, fresh])
        db.commit()

    try:
        result = worker.recover_pending_tasks(stale_after_seconds=120, limit=100)
        assert result["reclaimed"] == 1
        assert result["resumed"] == 1
        assert (owner, stale_task_id) in calls
        assert (owner, fresh_task_id) not in calls
        with SessionLocal() as db:
            stale_row = db.scalar(select(Resource).where(
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string() == stale_task_id,
                Resource.owner_id == owner,
            ))
            assert stale_row.status == "accepted"
            assert stale_row.payload["events"][-1]["type"] == "task.degraded"
            assert stale_row.payload["events"][-1]["payload"]["execution_replayed"] is True
            fresh_row = db.scalar(select(Resource).where(
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string() == fresh_task_id,
                Resource.owner_id == owner,
            ))
            assert fresh_row.status == "planning"
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.owner_id == owner,
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string().in_([stale_task_id, fresh_task_id]),
            ).delete(synchronize_session=False)
            db.commit()
