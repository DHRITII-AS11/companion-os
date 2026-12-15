"""Independent WS-07 integration checks for the WS-03 Landing task API.

These tests mount the producer router in an isolated FastAPI application. They
exercise the public HTTP contract and real persistence/ownership boundaries;
they do not modify the production composition root or duplicate producer code.
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))


@pytest.fixture
def landing_api(monkeypatch):
    from app.db import SessionLocal, get_db
    from app.models import Resource, UserIdentity
    from app.security import require_local_access
    from app.landing.orchestration import router as router_module

    owner_id = "ws07-owner-" + uuid.uuid4().hex[:20]
    other_id = "ws07-other-" + uuid.uuid4().hex[:20]
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id=owner_id, handle=owner_id, display_name="WS07 Owner"),
            UserIdentity(id=other_id, handle=other_id, display_name="WS07 Other"),
        ])
        db.commit()

    active_actor = {"user_id": owner_id, "display_name": "WS07 Owner"}

    def actor_override():
        return dict(active_actor)

    def db_override():
        with SessionLocal() as db:
            db.info["principal_id"] = active_actor["user_id"]
            yield db

    # Keep tasks pending so this suite can deterministically exercise cancellation,
    # event replay and tenant isolation without invoking the model/provider runtime.
    monkeypatch.setattr(router_module, "_process_task", lambda *_args: None)

    test_app = FastAPI()
    test_app.include_router(router_module.router)
    test_app.dependency_overrides[require_local_access] = actor_override
    test_app.dependency_overrides[get_db] = db_override

    try:
        with TestClient(test_app) as client:
            yield client, active_actor, owner_id, other_id
    finally:
        with SessionLocal() as db:
            db.info["principal_id"] = owner_id
            db.query(Resource).filter(
                Resource.owner_id == owner_id,
                Resource.resource_type.in_(["landing_task", "landing_conversation"]),
            ).delete(synchronize_session=False)
            db.commit()
        with SessionLocal() as db:
            db.query(UserIdentity).filter(UserIdentity.id.in_([owner_id, other_id])).delete(
                synchronize_session=False
            )
            db.commit()


def _create_conversation(client: TestClient) -> str:
    response = client.post("/api/v1/landing/conversations", json={"title": "WS-07 integration"})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert set(payload) == {"data", "meta"}
    assert payload["meta"]["api_version"] == "1.0"
    return payload["data"]["conversation_id"]


def test_task_admission_idempotency_and_conflict_are_observable_at_http_boundary(landing_api):
    client, _actor, _owner_id, _other_id = landing_api
    conversation_id = _create_conversation(client)
    headers = {"Idempotency-Key": "ws07-integration-" + uuid.uuid4().hex}

    first = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={"message": "Check the task admission boundary."},
        headers=headers,
    )
    assert first.status_code == 200, first.text
    first_data = first.json()["data"]
    task_id = first_data["task"]["task_id"]
    assert first_data["task"]["status"] == "accepted"
    assert first_data["task"]["status_version"] >= 1

    replay = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={"message": "Check the task admission boundary."},
        headers=headers,
    )
    assert replay.status_code == 200, replay.text
    assert replay.json()["data"]["task"]["task_id"] == task_id

    conflict = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={"message": "A different body must not reuse the key."},
        headers=headers,
    )
    assert conflict.status_code == 409

    missing_key = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={"message": "No idempotency key."},
    )
    assert missing_key.status_code == 422

    task = client.get(f"/api/v1/landing/tasks/{task_id}")
    assert task.status_code == 200
    snapshot = task.json()["data"]["task"]
    assert snapshot["task_id"] == task_id
    assert not ({"owner_id", "principal_id", "actor", "permissions"} & set(snapshot))


def test_task_api_rejects_execution_and_never_trusts_client_actor_fields(landing_api):
    client, _actor, _owner_id, _other_id = landing_api
    conversation_id = _create_conversation(client)
    execution = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={
            "message": "Try to execute an arbitrary capability.",
            "execution_preference": "execute_allowed",
            "actor": {"user_id": "attacker"},
            "owner_id": "attacker",
            "principal_id": "attacker",
            "access_tier": "admin",
            "permissions": ["*"],
        },
        headers={"Idempotency-Key": "ws07-exec-denied-" + uuid.uuid4().hex},
    )
    assert execution.status_code == 409
    assert "not enabled" in execution.json()["detail"].lower()

    informational = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={
            "message": "Only create an informational task.",
            "actor": {"user_id": "attacker"},
            "owner_id": "attacker",
            "principal_id": "attacker",
            "access_tier": "admin",
            "permissions": ["*"],
        },
        headers={"Idempotency-Key": "ws07-info-task-" + uuid.uuid4().hex},
    )
    assert informational.status_code == 200
    task_id = informational.json()["data"]["task"]["task_id"]
    # The response is a server-owned task projection, never an echo of client authority.
    assert informational.json()["data"]["task"]["task_id"] == task_id
    assert not ({"owner_id", "principal_id", "actor", "permissions"} &
                set(informational.json()["data"]["task"]))


def test_event_replay_cancel_transition_and_cross_principal_non_disclosure(landing_api):
    client, active_actor, _owner_id, other_id = landing_api
    conversation_id = _create_conversation(client)
    submitted = client.post(
        f"/api/v1/landing/conversations/{conversation_id}/tasks",
        json={"message": "Keep this task pending for event assertions."},
        headers={"Idempotency-Key": "ws07-event-" + uuid.uuid4().hex},
    )
    assert submitted.status_code == 200, submitted.text
    task_id = submitted.json()["data"]["task"]["task_id"]

    cancelled = client.post(f"/api/v1/landing/tasks/{task_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["data"]["task"]["status"] == "cancelled"

    stream = client.get(f"/api/v1/landing/tasks/{task_id}/events?after=0")
    assert stream.status_code == 200
    assert stream.headers["content-type"].startswith("text/event-stream")
    assert "task.accepted" in stream.text
    assert "task.cancelled" in stream.text

    # Parse event IDs from the SSE frames and assert a strictly increasing replay.
    sequences = []
    for frame in stream.text.split("\n\n"):
        for line in frame.splitlines():
            if line.startswith("id: "):
                sequences.append(int(line[4:]))
    assert sequences == sorted(set(sequences))
    assert sequences == [1, 2]

    active_actor["user_id"] = other_id
    assert client.get(f"/api/v1/landing/tasks/{task_id}").status_code == 404
    assert client.get(f"/api/v1/landing/tasks/{task_id}/events?after=0").status_code == 404
    assert client.get(f"/api/v1/landing/conversations/{conversation_id}").status_code == 404


def test_principal_guard_rejects_implicit_local_identity():
    from fastapi import HTTPException
    from app.landing.orchestration.router import _principal

    with pytest.raises(HTTPException) as missing:
        _principal({})
    assert missing.value.status_code == 401

    with pytest.raises(HTTPException) as legacy:
        _principal({"user_id": "local", "legacy_local": True})
    assert legacy.value.status_code == 401
