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



# Only backend-authored lifecycle fields cross the SSE boundary. New event types
# require an explicit public projection; model/provider payloads are never copied.
_PUBLIC_EVENT_FIELDS = {
    "task.accepted": {"message_id"},
    "task.step.progress": {"phase"},
    "task.degraded": {"reason", "execution_replayed", "status"},
    "task.partially_completed": {"status", "evidence_count"},
    "task.completed": {"status", "evidence_count"},
    "task.failed": {"code"},
    "task.cancelled": {"reason"},
}
_SAFE_PHASES = {"planning", "understanding", "verifying"}
_SAFE_REASONS = {
    "model_unavailable", "worker_interrupted_recovered", "user_requested",
}
_SAFE_FAILURE_CODES = {"PROCESSING_FAILED"}


def public_task_event(event: Any) -> dict[str, Any] | None:
    """Project an internal persisted event into the allowlisted public SSE shape."""
    if not isinstance(event, dict):
        return None
    event_type = event.get("type")
    allowed = _PUBLIC_EVENT_FIELDS.get(event_type)
    if allowed is None:
        return None
    sequence = event.get("sequence")
    event_id = event.get("event_id")
    version = event.get("event_version")
    task_id = event.get("task_id")
    conversation_id = event.get("conversation_id")
    occurred_at = event.get("occurred_at")
    payload = event.get("payload")
    if (not isinstance(event_id, str) or len(event_id) > 80
            or isinstance(sequence, bool) or not isinstance(sequence, int) or sequence < 1
            or version != 1 or not isinstance(task_id, str)
            or not isinstance(conversation_id, str) or not isinstance(occurred_at, str)
            or not isinstance(payload, dict)):
        return None
    safe: dict[str, Any] = {}
    for key in allowed:
        value = payload.get(key)
        if value is None:
            continue
        if key == "phase" and value not in _SAFE_PHASES:
            continue
        if key == "reason" and value not in _SAFE_REASONS:
            continue
        if key == "code" and value not in _SAFE_FAILURE_CODES:
            continue
        if key == "execution_replayed" and not isinstance(value, bool):
            continue
        if key == "status" and value not in {
            "completed", "partially_completed", "failed", "cancelled",
        }:
            continue
        if key == "evidence_count" and (
            isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 8
        ):
            continue
        if key == "message_id" and not isinstance(value, str):
            continue
        safe[key] = value
    return {
        "event_id": event_id, "event_version": 1,
        "task_id": task_id, "conversation_id": conversation_id,
        "sequence": sequence, "occurred_at": occurred_at,
        "type": event_type, "payload": safe,
    }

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
