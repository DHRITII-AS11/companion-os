"""Durable landing task snapshots and append-only event projections on owned Resources."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import hashlib
import json
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resource

TASK_TYPE = "landing_task"
CONVERSATION_TYPE = "landing_conversation"
MAX_EVENTS = 500


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_digest(value: Any) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return "sha256:" + hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def append_event(task: dict[str, Any], event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    events = list(task.get("events", []))
    if len(events) >= MAX_EVENTS:
        raise HTTPException(409, "Task event retention limit reached")
    event = {
        "event_id": str(uuid.uuid4()),
        "event_version": 1,
        "task_id": task["task_id"],
        "conversation_id": task["conversation_id"],
        "sequence": len(events) + 1,
        "occurred_at": now(),
        "type": event_type,
        "payload": payload,
    }
    events.append(event)
    task["events"] = events
    return event


def task_snapshot(row: Resource) -> dict[str, Any]:
    payload = row.payload
    return {
        "task_id": payload["task_id"],
        "conversation_id": payload["conversation_id"],
        "status": row.status,
        "status_version": int(payload.get("status_version", 1)),
        "plan": payload.get("plan"),
        "created_at": payload["created_at"],
        "updated_at": payload["updated_at"],
        "completed_at": payload.get("completed_at"),
    }


def get_owned_task(db: Session, actor_id: str, task_id: str) -> Resource:
    row = db.scalar(select(Resource).where(
        Resource.resource_type == TASK_TYPE,
        Resource.payload["task_id"].as_string() == task_id,
        Resource.owner_id == actor_id,
    ))
    if row is None:
        raise HTTPException(404, "Task not found")
    return row
