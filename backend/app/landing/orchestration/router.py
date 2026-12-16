"""Versioned Living Intelligence Landing API (principal-only until Chat 06 guest auth)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
import hashlib
import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session
import time

from app.db import get_db, SessionLocal
from app.models import Resource, UserIdentity
from app.security import require_local_access, consume_shared_rate_limit
from app.config import settings
from app.guest_trial_routes import require_guest_access
from app.landing.intelligence.access import actor_context_from_guest_resolver, intelligence_limits
from app.landing.intelligence.gateway import synthesize_response
from app.landing.orchestration.store import (
    CONVERSATION_TYPE, TASK_TYPE, append_event, canonical_digest,
    get_owned_task, now, task_snapshot, public_task_event,
)
from app.landing.orchestration.capabilities import default_landing_capability_service

router = APIRouter(prefix="/api/v1/landing", tags=["Living Intelligence Landing"])
LANDING_CAPABILITY_SERVICE = default_landing_capability_service()


class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=120)


class TaskCreate(BaseModel):
    message: str = Field(min_length=1, max_length=12_000)
    execution_preference: Literal["suggest_only", "execute_allowed"] = "suggest_only"
    client_context: dict[str, str] = Field(default_factory=dict, max_length=8)


class ApprovalDecision(BaseModel):
    decision: Literal["approve", "reject"]
    plan_revision: int = Field(ge=1)
    confirmation_text: str = Field(default="", max_length=500)


def _principal(actor: dict[str, Any]) -> str:
    principal_id = actor.get("user_id")
    if actor.get("legacy_local") or not isinstance(principal_id, str) or not principal_id:
        # Development's implicit local principal and the master provisioning token
        # are intentionally not accepted as landing user sessions.
        raise HTTPException(401, "A valid principal access token is required")
    return principal_id


def _request_id(request: Request) -> str:
    supplied = request.headers.get("X-Request-ID", "")
    if 8 <= len(supplied) <= 80 and all(c.isalnum() or c in "-_." for c in supplied):
        return supplied
    return "req_" + uuid.uuid4().hex


def _envelope(data: Any, request_id: str) -> dict[str, Any]:
    return {"data": data, "meta": {
        "api_version": "1.0", "request_id": request_id,
        "served_at": datetime.now(timezone.utc).isoformat(),
    }}


def _conversation(db: Session, actor_id: str, conversation_id: str) -> Resource:
    row = db.scalar(select(Resource).where(
        Resource.resource_type == CONVERSATION_TYPE,
        Resource.payload["conversation_id"].as_string() == conversation_id,
        Resource.owner_id == actor_id,
    ))
    if row is None:
        raise HTTPException(404, "Conversation not found")
    return row


@router.get("/guest/session")
def get_guest_session(request: Request, context=Depends(require_guest_access)):
    """Expose the trusted guest identity and its A0 policy without enabling model work."""
    actor = actor_context_from_guest_resolver(context)
    limits = intelligence_limits(actor)
    return _envelope({
        "actor": {
            "kind": actor.kind,
            "guest_id": actor.actor_id,
            "guest_session_id": actor.guest_session_id,
            "principal_id": None,
        },
        "policy": {
            "model_access": limits.model_access,
            "requests_per_session": limits.requests_per_session,
            "conversation_messages": limits.conversation_messages,
            "tools": limits.tools,
            "agents": limits.agents,
            "file_uploads": limits.file_uploads,
            "external_integrations": limits.external_integrations,
        },
        "landing_access": "identity_only",
    }, _request_id(request))


@router.get("/session")
def get_session(actor=Depends(require_local_access)):
    principal_id = _principal(actor)
    return {"actor": {"kind": "principal", "access_tier": "authenticated",
                      "principal_id": principal_id, "display_name": actor["display_name"]},
            "policy_version": "principal-v1"}


@router.post("/conversations")
def create_conversation(body: ConversationCreate, request: Request,
                        db: Session = Depends(get_db), actor=Depends(require_local_access)):
    actor_id = _principal(actor)
    stamp = now()
    conversation_id = str(uuid.uuid4())
    row = Resource(
        resource_type=CONVERSATION_TYPE, title=body.title.strip() or "New conversation",
        status="active", payload={"conversation_id": conversation_id, "messages": [],
                                  "created_at": stamp, "updated_at": stamp, "last_task_id": None},
    )
    db.add(row)
    db.commit()
    return _envelope({"conversation_id": conversation_id, "status": "active",
                      "title": row.title, "created_at": stamp, "updated_at": stamp,
                      "last_task_id": None, "messages": [], "next_cursor": None},
                     _request_id(request))


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, request: Request,
                     cursor: str | None = Query(default=None, max_length=64),
                     db: Session = Depends(get_db), actor=Depends(require_local_access)):
    actor_id = _principal(actor)
    row = _conversation(db, actor_id, conversation_id)
    stored_messages = row.payload.get("messages", [])
    if not isinstance(stored_messages, list):
        stored_messages = []
    end = len(stored_messages)
    if cursor is not None:
        cursor_index = next(
            (index for index, item in enumerate(stored_messages)
             if isinstance(item, dict) and item.get("message_id") == cursor),
            None,
        )
        if cursor_index is None:
            raise HTTPException(400, "Conversation cursor is invalid or expired")
        end = cursor_index
    start = max(0, end - 50)
    page = stored_messages[start:end]
    messages = []
    for item in page:
        if not isinstance(item, dict):
            continue
        projected = {
            "message_id": item.get("message_id"),
            "role": item.get("role"),
            "content": item.get("content", ""),
            "created_at": item.get("created_at"),
        }
        evidence = item.get("evidence", [])
        if isinstance(evidence, list):
            projected["evidence"] = [
                {"reference": entry.get("source_ref", entry.get("reference", "")),
                 "label": entry.get("title", entry.get("label", ""))}
                for entry in evidence
                if isinstance(entry, dict)
                and isinstance(entry.get("source_ref", entry.get("reference")), str)
                and isinstance(entry.get("title", entry.get("label")), str)
            ][:8]
        messages.append(projected)
    return _envelope({
        "conversation_id": conversation_id, "status": row.status, "title": row.title,
        "created_at": row.payload["created_at"], "updated_at": row.payload["updated_at"],
        "last_task_id": row.payload.get("last_task_id"),
        "messages": messages, "next_cursor": (page[0].get("message_id") if start > 0 and page else None),
    }, _request_id(request))


def _process_task(actor_id: str, task_id: str) -> None:
    """Process an admitted task only for an active registered principal."""
    with SessionLocal() as db:
        # Never reinterpret a guest ID as a principal tenant key. Guest Landing
        # is identity-only/A0 and has no Resource-backed task execution path.
        principal = db.get(UserIdentity, actor_id)
        if principal is None or not principal.is_active:
            return
        db.info["principal_id"] = actor_id
        row = get_owned_task(db, actor_id, task_id)
        if row.status != "accepted":
            return
        payload = dict(row.payload)
        expected_updated_at = row.updated_at
        payload["status_version"] = int(payload.get("status_version", 1)) + 1
        payload["updated_at"] = now()
        append_event(payload, "task.step.progress", {"phase": "planning"})
        claimed = db.execute(update(Resource).where(
            Resource.id == row.id,
            Resource.resource_type == TASK_TYPE,
            Resource.owner_id == actor_id,
            Resource.status == "accepted",
            Resource.updated_at == expected_updated_at,
        ).values(status="planning", payload=payload).execution_options(synchronize_session=False))
        if claimed.rowcount != 1:
            db.rollback()
            return
        db.commit()
        try:
            conversation = db.scalar(select(Resource).where(
                Resource.resource_type == CONVERSATION_TYPE,
                Resource.payload["conversation_id"].as_string() == payload["conversation_id"],
                Resource.owner_id == actor_id,
            ))
            if conversation is None:
                raise RuntimeError("Conversation unavailable")
            user_message = next((item for item in conversation.payload.get("messages", [])
                                 if item.get("message_id") == payload["user_message_id"]), None)
            if not user_message or not isinstance(user_message.get("content"), str):
                raise RuntimeError("Admitted user message unavailable")
            response = synthesize_response(db=db, actor_id=actor_id, message=user_message["content"])
            db.expire_all()
            row = get_owned_task(db, actor_id, task_id)
            if row.status == "cancelled":
                return
            payload = dict(row.payload)
            stamp = now()
            status = "completed" if response["model"]["status"] == "configured" else "partially_completed"
            expected_updated_at = row.updated_at
            payload["status_version"] = int(payload.get("status_version", 1)) + 1
            payload["updated_at"] = stamp
            payload["completed_at"] = stamp
            if status == "completed":
                append_event(payload, "task.completed",
                             {"status": status, "evidence_count": len(response["evidence"])})
            else:
                append_event(payload, "task.degraded",
                             {"status": status, "reason": "model_unavailable"})
                append_event(payload, "task.partially_completed",
                             {"status": status, "evidence_count": len(response["evidence"])})
            finalized = db.execute(update(Resource).where(
                Resource.id == row.id,
                Resource.resource_type == TASK_TYPE,
                Resource.owner_id == actor_id,
                Resource.status == "planning",
                Resource.updated_at == expected_updated_at,
            ).values(status=status, payload=payload).execution_options(synchronize_session=False))
            if finalized.rowcount != 1:
                db.rollback()
                return
            conversation = db.scalar(select(Resource).where(
                Resource.resource_type == CONVERSATION_TYPE,
                Resource.payload["conversation_id"].as_string() == payload["conversation_id"],
                Resource.owner_id == actor_id,
            ).with_for_update())
            if conversation is not None:
                conversation_payload = dict(conversation.payload)
                messages = list(conversation_payload.get("messages", []))
                messages.append({
                    "message_id": payload["assistant_message_id"], "role": "assistant",
                    "content": response["text"], "created_at": stamp,
                    "evidence": response["evidence"], "limitations": response["limitations"],
                    "actions_performed": [],
                })
                conversation.payload = {**conversation_payload, "messages": messages,
                                        "updated_at": stamp, "last_task_id": task_id}
            db.commit()
        except Exception:
            db.rollback()
            failed = get_owned_task(db, actor_id, task_id)
            if failed.status in {"completed", "partially_completed", "cancelled"}:
                return
            failed_payload = dict(failed.payload)
            expected_updated_at = failed.updated_at
            failed_payload["status_version"] = int(failed_payload.get("status_version", 1)) + 1
            failed_payload["updated_at"] = now()
            failed_payload["completed_at"] = failed_payload["updated_at"]
            append_event(failed_payload, "task.failed", {"code": "PROCESSING_FAILED"})
            failed_update = db.execute(update(Resource).where(
                Resource.id == failed.id,
                Resource.resource_type == TASK_TYPE,
                Resource.owner_id == actor_id,
                Resource.status == failed.status,
                Resource.updated_at == expected_updated_at,
            ).values(status="failed", payload=failed_payload).execution_options(synchronize_session=False))
            if failed_update.rowcount != 1:
                db.rollback()
                return
            db.commit()


@router.post("/conversations/{conversation_id}/tasks")
def create_task(conversation_id: str, body: TaskCreate, request: Request, background_tasks: BackgroundTasks,
                idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
                db: Session = Depends(get_db), actor=Depends(require_local_access)):
    actor_id = _principal(actor)
    if body.execution_preference != "suggest_only":
        raise HTTPException(
            409,
            "Capability execution is not enabled for landing v1; submit with suggest_only",
        )
    if not consume_shared_rate_limit(
        f"landing-task:{actor_id}",
        max(10, int(settings.rate_limit_requests)),
        max(10, int(settings.rate_limit_window_seconds)),
    ):
        raise HTTPException(429, "Landing task rate limit exceeded")
    if not idempotency_key or not 16 <= len(idempotency_key) <= 128 or any(ord(c) < 33 or ord(c) > 126 for c in idempotency_key):
        raise HTTPException(422, "A 16–128 character visible-ASCII Idempotency-Key is required")
    # Serialize admissions for a principal on databases that support row-level locks.
    # This makes the idempotency lookup and task/conversation writes one guarded transaction.
    principal_row = db.scalar(
        select(UserIdentity).where(UserIdentity.id == actor_id).with_for_update()
    )
    if principal_row is None:
        raise HTTPException(401, "Authenticated principal record is unavailable")
    conversation = _conversation(db, actor_id, conversation_id)
    message = body.message.strip()
    if not message:
        raise HTTPException(422, "Message must not be empty")
    request_digest = canonical_digest({"conversation_id": conversation_id, "body": body.model_dump()})
    # Replays return the original task; reusing the key with a different body conflicts.
    existing = db.scalar(select(Resource).where(
        Resource.resource_type == TASK_TYPE,
        Resource.owner_id == actor_id,
        Resource.payload["idempotency_key"].as_string() == idempotency_key,
    ).limit(1))
    if existing is not None:
        if existing.payload.get("request_digest") != request_digest:
            raise HTTPException(409, "Idempotency key was already used with a different request body")
        return _envelope({"task": task_snapshot(existing),
                          "user_message_id": existing.payload["user_message_id"]}, _request_id(request))
    stamp = now()
    task_id = str(uuid.uuid4())
    user_message_id = str(uuid.uuid4())
    assistant_message_id = str(uuid.uuid4())
    task = {
        "task_id": task_id, "conversation_id": conversation_id,
        "status_version": 1, "plan": None, "created_at": stamp, "updated_at": stamp,
        "completed_at": None, "idempotency_key": idempotency_key,
        "request_digest": request_digest, "user_message_id": user_message_id,
        "assistant_message_id": assistant_message_id, "events": [],
        "execution_preference": body.execution_preference,
    }
    append_event(task, "task.accepted", {"message_id": user_message_id})
    task_row = Resource(resource_type=TASK_TYPE, title=message[:180], status="accepted", payload=task)
    db.add(task_row)
    conversation_payload = dict(conversation.payload)
    messages = list(conversation_payload.get("messages", []))
    messages.append({"message_id": user_message_id, "role": "user", "content": message, "created_at": stamp})
    conversation_payload.update({"messages": messages, "last_task_id": task_id, "updated_at": stamp})
    conversation.payload = conversation_payload
    db.commit()
    # Persist admission before handing off work. The in-process background runner is
    # a v1 integration bridge, not a distributed queue or crash-recovery guarantee.
    background_tasks.add_task(_process_task, actor_id, task_id)
    return _envelope({"task": task_snapshot(task_row), "user_message_id": user_message_id},
                     _request_id(request))


@router.get("/tasks/{task_id}")
def get_task(task_id: str, request: Request, db: Session = Depends(get_db),
             actor=Depends(require_local_access)):
    row = get_owned_task(db, _principal(actor), task_id)
    return _envelope({"task": task_snapshot(row)}, _request_id(request))


@router.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str, request: Request, db: Session = Depends(get_db),
                actor=Depends(require_local_access)):
    row = get_owned_task(db, _principal(actor), task_id)
    if row.status in {"completed", "partially_completed", "failed", "cancelled", "rejected"}:
        return _envelope({"task": task_snapshot(row)}, _request_id(request))
    payload = dict(row.payload)
    expected_updated_at = row.updated_at
    payload["status_version"] = int(payload.get("status_version", 1)) + 1
    payload["updated_at"] = now()
    append_event(payload, "task.cancelled", {"reason": "user_requested"})
    changed = db.execute(update(Resource).where(
        Resource.id == row.id,
        Resource.resource_type == TASK_TYPE,
        Resource.owner_id == _principal(actor),
        Resource.status.in_(["accepted", "planning"]),
        Resource.updated_at == expected_updated_at,
    ).values(status="cancelled", payload=payload).execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Task state changed before cancellation; reload its current state")
    db.commit()
    db.expire(row)
    db.refresh(row)
    return _envelope({"task": task_snapshot(row)}, _request_id(request))


@router.get("/tasks/{task_id}/events")
def stream_task_events(task_id: str, request: Request, after: int = 0,
                       actor=Depends(require_local_access)):
    actor_id = _principal(actor)
    if after < 0:
        raise HTTPException(422, "Event cursor must be non-negative")
    # Authorize before response headers are sent; generator-time HTTP errors cannot
    # reliably be translated into a normal 404 response after streaming has begun.
    with SessionLocal() as authorization_db:
        authorization_db.info["principal_id"] = actor_id
        get_owned_task(authorization_db, actor_id, task_id)

    def generate():
        cursor = after
        deadline = time.monotonic() + 55
        while time.monotonic() < deadline:
            with SessionLocal() as stream_db:
                stream_db.info["principal_id"] = actor_id
                row = get_owned_task(stream_db, actor_id, task_id)
                events = [event for event in row.payload.get("events", [])
                          if event["sequence"] > cursor]
                terminal = row.status in {"completed", "partially_completed", "failed", "cancelled", "rejected"}
            for event in events:
                cursor = event["sequence"]
                public_event = public_task_event(event)
                if public_event is None:
                    continue
                yield f"id: {cursor}\nevent: {public_event['type']}\ndata: {json.dumps(public_event, separators=(',', ':'))}\n\n"
            if terminal and not events:
                break
            if not events:
                yield ": keep-alive\n\n"
                time.sleep(1)
    return StreamingResponse(generate(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.post("/tasks/{task_id}/approvals/{approval_id}")
def decide_approval(task_id: str, approval_id: str, body: ApprovalDecision,
                    request: Request, db: Session = Depends(get_db),
                    actor=Depends(require_local_access),
                    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    # No landing capability registry/approval issuer is enabled in this increment.
    # Explicitly deny rather than fabricate an approval or execute through route handlers.
    _ = get_owned_task(db, _principal(actor), task_id)
    raise HTTPException(409, "No approval is pending for this task; landing v1 currently enables informational A0/A1 work only")


@router.get("/capabilities")
def list_capabilities(request: Request, actor=Depends(require_local_access)):
    """Return only the authenticated principal's canonical, policy-filtered catalogue."""
    actor_id = _principal(actor)
    items = LANDING_CAPABILITY_SERVICE.public_catalogue(actor_id)
    return _envelope({"items": items}, _request_id(request))
