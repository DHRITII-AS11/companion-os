"""Startup recovery for persisted landing tasks.

The API persists task admission before scheduling its in-process bridge. Chat 00 may
call recover_pending_tasks() from the application lifespan after database readiness.
Only informational tasks are recoverable here; capability execution remains disabled.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import select, update

from app.db import SessionLocal
from app.models import Resource, UserIdentity
from app.landing.orchestration.store import TASK_TYPE, append_event, get_owned_task, now


DEFAULT_STALE_AFTER_SECONDS = 120
DEFAULT_RECOVERY_BATCH_SIZE = 100


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def recover_pending_tasks(*, process_task: Callable[[str, str], None],
                          stale_after_seconds: int = DEFAULT_STALE_AFTER_SECONDS,
                          limit: int = DEFAULT_RECOVERY_BATCH_SIZE) -> dict[str, int]:
    """Resume committed accepted tasks and reclaim stale read-only planning tasks.

    The compare-and-swap transition makes this safe to call from multiple application
    workers. A planning task is replayed only after its lease expires. No capability
    side effect can be replayed because the landing capability runtime is fail-closed.
    """
    if not callable(process_task):
        raise ValueError("process_task callback is required")
    if not isinstance(stale_after_seconds, int) or not 30 <= stale_after_seconds <= 3600:
        raise ValueError("stale_after_seconds must be between 30 and 3600")
    if not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("limit must be between 1 and 500")

    cutoff = datetime.now(timezone.utc) - timedelta(seconds=stale_after_seconds)
    with SessionLocal() as db:
        # Do not let a backlog of fresh planning leases occupy the batch window
        # and starve older accepted tasks. Only eligible work enters the bounded
        # candidate set; fresh planning rows are not candidates yet.
        rows = db.scalars(
            select(Resource)
            .join(UserIdentity, UserIdentity.id == Resource.owner_id)
            .where(
                UserIdentity.is_active.is_(True),
                Resource.resource_type == TASK_TYPE,
                (Resource.status == "accepted")
                | ((Resource.status == "planning") & (Resource.updated_at <= cutoff)),
            )
            .order_by(Resource.created_at.asc())
            .limit(limit)
        ).all()
        candidates = [
            (row.owner_id, row.payload.get("task_id"), row.status, row.updated_at)
            for row in rows
            if isinstance(row.owner_id, str) and isinstance(row.payload, dict)
            and isinstance(row.payload.get("task_id"), str)
        ]

    resumed = 0
    reclaimed = 0
    skipped = 0
    for actor_id, task_id, observed_status, observed_updated_at in candidates:
        if observed_status == "planning":
            if _utc(observed_updated_at) > cutoff:
                skipped += 1
                continue
            with SessionLocal() as db:
                db.info["principal_id"] = actor_id
                row = get_owned_task(db, actor_id, task_id)
                if row.status != "planning" or row.updated_at != observed_updated_at:
                    skipped += 1
                    continue
                payload: dict[str, Any] = dict(row.payload)
                payload["status_version"] = int(payload.get("status_version", 1)) + 1
                payload["updated_at"] = now()
                try:
                    append_event(payload, "task.degraded", {
                        "reason": "worker_interrupted_recovered",
                        "execution_replayed": True,
                    })
                except Exception:
                    db.rollback()
                    skipped += 1
                    continue
                changed = db.execute(update(Resource).where(
                    Resource.id == row.id,
                    Resource.resource_type == TASK_TYPE,
                    Resource.owner_id == actor_id,
                    Resource.status == "planning",
                    Resource.updated_at == observed_updated_at,
                ).values(status="accepted", payload=payload).execution_options(synchronize_session=False))
                if changed.rowcount != 1:
                    db.rollback()
                    skipped += 1
                    continue
                db.commit()
                reclaimed += 1
        try:
            process_task(actor_id, task_id)
        except Exception:
            # A single task callback must not abort recovery of the remaining batch.
            # The task remains persisted and can be retried by the next recovery pass.
            skipped += 1
            continue
        resumed += 1
    return {"resumed": resumed, "reclaimed": reclaimed, "skipped": skipped}
