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
    process_task = lambda actor_id, task_id: calls.append((actor_id, task_id))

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
                "status_version": 2, "events": [], "created_at": "2026-12-15T00:00:00+00:00",
                "updated_at": "2026-12-15T00:00:00+00:00",
            },
        )
        db.add_all([stale, fresh])
        db.commit()

    try:
        result = worker.recover_pending_tasks(process_task=process_task, stale_after_seconds=120, limit=100)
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


def test_recovery_resumes_persisted_accepted_tasks_and_skips_fresh_planning():
    owner = "landing-recovery-accepted"
    accepted_task_id = str(uuid.uuid4())
    fresh_task_id = str(uuid.uuid4())
    conversation_id = str(uuid.uuid4())
    calls = []

    with SessionLocal() as db:
        if db.get(UserIdentity, owner) is None:
            db.add(UserIdentity(id=owner, handle=owner, display_name="Recovery Accepted"))
            db.commit()
        db.add_all([
            Resource(
                owner_id=owner, resource_type=TASK_TYPE, title="accepted",
                status="accepted",
                payload={
                    "task_id": accepted_task_id, "conversation_id": conversation_id,
                    "status_version": 1, "events": [],
                    "created_at": "2026-12-15T00:00:00+00:00",
                    "updated_at": "2026-12-15T00:00:00+00:00",
                },
            ),
            Resource(
                owner_id=owner, resource_type=TASK_TYPE, title="fresh planning",
                status="planning", updated_at=datetime.now(timezone.utc),
                payload={
                    "task_id": fresh_task_id, "conversation_id": conversation_id,
                    "status_version": 2, "events": [],
                    "created_at": "2026-12-15T00:00:00+00:00",
                    "updated_at": "2026-12-15T00:00:00+00:00",
                },
            ),
        ])
        db.commit()

    try:
        result = worker.recover_pending_tasks(
            process_task=lambda actor_id, task_id: calls.append((actor_id, task_id)),
            stale_after_seconds=120,
            limit=100,
        )
        assert result == {"resumed": 1, "reclaimed": 0, "skipped": 0}
        assert calls == [(owner, accepted_task_id)]
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.owner_id == owner,
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string().in_([accepted_task_id, fresh_task_id]),
            ).delete(synchronize_session=False)
            db.commit()


def test_recovery_rejects_unsafe_batch_parameters():
    import pytest

    with pytest.raises(ValueError, match="process_task"):
        worker.recover_pending_tasks(process_task=None)
    with pytest.raises(ValueError, match="stale_after_seconds"):
        worker.recover_pending_tasks(process_task=lambda *_: None, stale_after_seconds=1)
    with pytest.raises(ValueError, match="limit"):
        worker.recover_pending_tasks(process_task=lambda *_: None, limit=501)


def test_recovery_batch_does_not_starve_accepted_tasks_behind_fresh_planning_rows():
    owner = "landing-recovery-no-starvation"
    fresh_ids = [str(uuid.uuid4()) for _ in range(3)]
    accepted_id = str(uuid.uuid4())
    conversation_id = str(uuid.uuid4())
    calls = []

    with SessionLocal() as db:
        if db.get(UserIdentity, owner) is None:
            db.add(UserIdentity(id=owner, handle=owner, display_name="Recovery Fairness"))
            db.commit()
        db.add_all([
            Resource(
                owner_id=owner, resource_type=TASK_TYPE, title="fresh planning",
                status="planning", updated_at=datetime.now(timezone.utc),
                payload={
                    "task_id": task_id, "conversation_id": conversation_id,
                    "status_version": 2, "events": [],
                    "created_at": "2026-12-15T00:00:00+00:00",
                    "updated_at": "2026-12-15T00:00:00+00:00",
                },
            )
            for task_id in fresh_ids
        ])
        db.add(Resource(
            owner_id=owner, resource_type=TASK_TYPE, title="accepted behind fresh rows",
            status="accepted",
            payload={
                "task_id": accepted_id, "conversation_id": conversation_id,
                "status_version": 1, "events": [],
                "created_at": "2026-12-15T00:00:00+00:00",
                "updated_at": "2026-12-15T00:00:00+00:00",
            },
        ))
        db.commit()

    try:
        result = worker.recover_pending_tasks(
            process_task=lambda actor_id, task_id: calls.append((actor_id, task_id)),
            stale_after_seconds=120,
            limit=1,
        )
        assert result == {"resumed": 1, "reclaimed": 0, "skipped": 0}
        assert calls == [(owner, accepted_id)]
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.owner_id == owner,
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string().in_([*fresh_ids, accepted_id]),
            ).delete(synchronize_session=False)
            db.commit()


def test_recovery_continues_when_one_task_callback_raises():
    owner = "landing-recovery-callback-error"
    task_ids = [str(uuid.uuid4()), str(uuid.uuid4())]
    conversation_id = str(uuid.uuid4())
    calls = []

    with SessionLocal() as db:
        if db.get(UserIdentity, owner) is None:
            db.add(UserIdentity(id=owner, handle=owner, display_name="Recovery Callback"))
            db.commit()
        db.add_all([
            Resource(
                owner_id=owner, resource_type=TASK_TYPE, title="accepted",
                status="accepted",
                payload={
                    "task_id": task_id, "conversation_id": conversation_id,
                    "status_version": 1, "events": [],
                    "created_at": "2026-12-15T00:00:00+00:00",
                    "updated_at": "2026-12-15T00:00:00+00:00",
                },
            )
            for task_id in task_ids
        ])
        db.commit()

    def process(actor_id, task_id):
        calls.append(task_id)
        if task_id == task_ids[0]:
            raise RuntimeError("simulated worker callback failure")

    try:
        result = worker.recover_pending_tasks(
            process_task=process, stale_after_seconds=120, limit=10,
        )
        assert result["resumed"] == 1
        assert result["skipped"] == 1
        assert set(calls) == set(task_ids)
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.owner_id == owner,
                Resource.resource_type == TASK_TYPE,
                Resource.payload["task_id"].as_string().in_(task_ids),
            ).delete(synchronize_session=False)
            db.commit()


def test_principal_task_worker_rejects_guest_identity_even_if_resource_row_is_forged():
    from app.landing.orchestration.router import _process_task

    guest_id = "guest-worker-boundary-only"
    task_id = str(uuid.uuid4())
    with SessionLocal() as db:
        db.add(Resource(
            owner_id=guest_id,
            resource_type=TASK_TYPE,
            title="must not run",
            status="accepted",
            payload={
                "task_id": task_id,
                "conversation_id": str(uuid.uuid4()),
                "status_version": 1,
                "events": [],
                "created_at": "2026-12-16T00:00:00+00:00",
                "updated_at": "2026-12-16T00:00:00+00:00",
            },
        ))
        db.commit()
    try:
        _process_task(guest_id, task_id)
        with SessionLocal() as db:
            row = db.scalar(select(Resource).where(
                Resource.resource_type == TASK_TYPE,
                Resource.owner_id == guest_id,
                Resource.payload["task_id"].as_string() == task_id,
            ))
            assert row is not None
            assert row.status == "accepted"
            assert row.payload["events"] == []
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.resource_type == TASK_TYPE,
                Resource.owner_id == guest_id,
                Resource.payload["task_id"].as_string() == task_id,
            ).delete(synchronize_session=False)
            db.commit()


def test_recovery_never_selects_guest_owned_resource_rows():
    guest_id = "guest-recovery-boundary-only"
    task_id = str(uuid.uuid4())
    calls = []
    with SessionLocal() as db:
        db.add(Resource(
            owner_id=guest_id,
            resource_type=TASK_TYPE,
            title="guest row must not enter principal recovery",
            status="accepted",
            payload={
                "task_id": task_id,
                "conversation_id": str(uuid.uuid4()),
                "status_version": 1,
                "events": [],
                "created_at": "2026-12-16T00:00:00+00:00",
                "updated_at": "2026-12-16T00:00:00+00:00",
            },
        ))
        db.commit()
    try:
        result = worker.recover_pending_tasks(
            process_task=lambda actor_id, recovered_task_id: calls.append(
                (actor_id, recovered_task_id)
            )
        )
        assert result == {"resumed": 0, "reclaimed": 0, "skipped": 0}
        assert calls == []
    finally:
        with SessionLocal() as db:
            db.query(Resource).filter(
                Resource.resource_type == TASK_TYPE,
                Resource.owner_id == guest_id,
                Resource.payload["task_id"].as_string() == task_id,
            ).delete(synchronize_session=False)
            db.commit()
