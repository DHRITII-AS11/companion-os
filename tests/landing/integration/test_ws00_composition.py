"""Phase 4 integration checks for the real Chat 00 application composition.

These tests mount no substitute FastAPI app: requests pass through the actual
application router, principal dependency and WS-03 Landing endpoints.
"""
from __future__ import annotations

import uuid
import threading

import app.main as composition_root
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.db import SessionLocal
from app.main import app
from app.models import Resource, UserIdentity
from app.security import issue_principal_token


def _seed_identity(identity_id: str) -> None:
    # The test seeds principals before entering TestClient for its request
    # assertions, so initialize the same versioned schema explicitly first.
    backend_root = Path(composition_root.__file__).resolve().parents[1]
    alembic_config = AlembicConfig(str(backend_root / "alembic.ini"))
    alembic_config.set_main_option("script_location", str(backend_root / "migrations"))
    alembic_command.upgrade(alembic_config, "head")
    with SessionLocal() as db:
        if db.get(UserIdentity, identity_id) is None:
            db.add(UserIdentity(
                id=identity_id,
                handle=identity_id,
                display_name="WS07 Phase 4 Integration",
            ))
            db.commit()


def _cleanup_identities(*identity_ids: str) -> None:
    with SessionLocal() as db:
        for identity_id in identity_ids:
            db.info["principal_id"] = identity_id
            db.execute(delete(Resource).where(
                Resource.owner_id == identity_id,
                Resource.resource_type.in_(("landing_task", "landing_conversation")),
            ))
            db.info.pop("principal_id", None)
            identity = db.get(UserIdentity, identity_id)
            if identity is not None:
                db.delete(identity)
        db.commit()


def test_real_application_composition_exposes_landing_and_enforces_principal_boundary(monkeypatch):
    owner_id = f"ws07-p4-owner-{uuid.uuid4().hex}"
    other_id = f"ws07-p4-other-{uuid.uuid4().hex}"
    _seed_identity(owner_id)
    _seed_identity(other_id)
    owner_token = issue_principal_token(owner_id)
    other_token = issue_principal_token(other_id)

    # Keep this HTTP composition test deterministic and provider-independent.
    # It exercises task admission, persistence, cancellation and SSE through the
    # real routes while Phase 3 separately covers worker lifecycle behavior.
    import app.landing.orchestration.router as landing_router
    monkeypatch.setattr(landing_router, "_process_task", lambda *_args: None)

    try:
        # FastAPI materializes deferred included-router routes during lifespan.
        # Inspect app.routes after TestClient startup, not before it.
        with TestClient(app) as client:
            route_paths = {route.path for route in app.routes if hasattr(route, "path")}
            assert "/api/v1/landing/session" in route_paths, f"session missing from composed app after lifespan; same_app={composition_root.app is app}; same_router={composition_root.landing_intelligence_router is landing_router.router}; app_router_paths={[getattr(route, 'path', None) for route in app.router.routes if 'landing' in getattr(route, 'path', '')]}; app_paths={[path for path in sorted(route_paths) if 'landing' in path]}; router paths={[getattr(route, 'path', None) for route in landing_router.router.routes]}"
            assert "/api/v1/landing/conversations" in route_paths
            assert "/api/v1/landing/tasks/{task_id}" in route_paths

            unauthenticated = client.get("/api/v1/landing/session")
            assert unauthenticated.status_code == 401

            for guest_authorization in (
                "Guest phase4-not-a-principal",
                "Guest eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJndWVzdCJ9.invalid",
                "Bearer guest_trial_session_not_a_principal",
            ):
                guest_credential = client.get(
                    "/api/v1/landing/session",
                    headers={"Authorization": guest_authorization},
                )
                assert guest_credential.status_code == 401

            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            other_headers = {"Authorization": f"Bearer {other_token}"}

            session = client.get("/api/v1/landing/session", headers=owner_headers)
            assert session.status_code == 200, session.text

            capabilities = client.get(
                "/api/v1/landing/capabilities",
                headers=owner_headers,
            )
            assert capabilities.status_code == 200, capabilities.text
            assert capabilities.json()["data"]["items"] == []

            created = client.post(
                "/api/v1/landing/conversations",
                headers=owner_headers,
                json={"title": "WS-07 Phase 4 composition integration"},
            )
            assert created.status_code == 200, created.text
            conversation_id = created.json()["data"]["conversation_id"]

            owner_read = client.get(
                f"/api/v1/landing/conversations/{conversation_id}",
                headers=owner_headers,
            )
            assert owner_read.status_code == 200, owner_read.text

            cross_principal_read = client.get(
                f"/api/v1/landing/conversations/{conversation_id}",
                headers=other_headers,
            )
            assert cross_principal_read.status_code == 404

            denied_execution = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers={
                    **owner_headers,
                    "Idempotency-Key": "ws07-phase4-execution-denied",
                },
                json={
                    "message": "Attempt a capability execution through the composed API.",
                    "execution_preference": "execute_allowed",
                },
            )
            assert denied_execution.status_code == 409

            task_request = {
                "message": "Verify informational task admission through the real app.",
                "execution_preference": "suggest_only",
            }
            missing_idempotency_key = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers=owner_headers,
                json=task_request,
            )
            assert missing_idempotency_key.status_code == 422

            malformed_idempotency_key = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers={**owner_headers, "Idempotency-Key": "short"},
                json=task_request,
            )
            assert malformed_idempotency_key.status_code == 422

            idempotency_key = "ws07-phase4-task-" + uuid.uuid4().hex
            admitted = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers={**owner_headers, "Idempotency-Key": idempotency_key},
                json=task_request,
            )
            assert admitted.status_code == 200, admitted.text
            task_id = admitted.json()["data"]["task"]["task_id"]

            replay = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers={**owner_headers, "Idempotency-Key": idempotency_key},
                json=task_request,
            )
            assert replay.status_code == 200, replay.text
            assert replay.json()["data"]["task"]["task_id"] == task_id

            conflicting_replay = client.post(
                f"/api/v1/landing/conversations/{conversation_id}/tasks",
                headers={**owner_headers, "Idempotency-Key": idempotency_key},
                json={**task_request, "message": "Different payload with the same idempotency key."},
            )
            assert conflicting_replay.status_code == 409

            owner_task = client.get(
                f"/api/v1/landing/tasks/{task_id}",
                headers=owner_headers,
            )
            assert owner_task.status_code == 200, owner_task.text

            approval_attempt = client.post(
                f"/api/v1/landing/tasks/{task_id}/approvals/not-issued",
                headers=owner_headers,
                json={"decision": "approve", "plan_revision": 1},
            )
            assert approval_attempt.status_code == 409

            for path in (
                f"/api/v1/landing/tasks/{task_id}",
                f"/api/v1/landing/tasks/{task_id}/events?after=0",
            ):
                response = client.get(path, headers=other_headers)
                assert response.status_code == 404

            cross_principal_cancel = client.post(
                f"/api/v1/landing/tasks/{task_id}/cancel",
                headers=other_headers,
            )
            assert cross_principal_cancel.status_code == 404

            cross_principal_approval = client.post(
                f"/api/v1/landing/tasks/{task_id}/approvals/not-issued",
                headers=other_headers,
                json={"decision": "approve", "plan_revision": 1},
            )
            assert cross_principal_approval.status_code == 404

            cancelled = client.post(
                f"/api/v1/landing/tasks/{task_id}/cancel",
                headers=owner_headers,
            )
            assert cancelled.status_code == 200, cancelled.text
            assert cancelled.json()["data"]["task"]["status"] == "cancelled"

            event_stream = client.get(
                f"/api/v1/landing/tasks/{task_id}/events?after=0",
                headers=owner_headers,
            )
            assert event_stream.status_code == 200
            assert event_stream.headers["content-type"].startswith("text/event-stream")
            assert "task.accepted" in event_stream.text
            assert "task.cancelled" in event_stream.text
            event_sequences = [
                int(line[4:])
                for line in event_stream.text.splitlines()
                if line.startswith("id: ")
            ]
            assert event_sequences
            assert event_sequences == sorted(set(event_sequences))
    finally:
        _cleanup_identities(owner_id, other_id)


def test_composition_lifespan_schedules_persisted_landing_task_recovery(monkeypatch):
    processed = threading.Event()
    recovery_callbacks = []

    def fake_process_task(actor_id: str, task_id: str) -> None:
        assert actor_id == "recovered-owner"
        assert task_id == "recovered-task"
        processed.set()

    def fake_recover_pending_tasks(*, process_task):
        assert callable(process_task)
        recovery_callbacks.append(process_task)
        process_task("recovered-owner", "recovered-task")
        return {"resumed": 1, "reclaimed": 0, "skipped": 0}

    monkeypatch.setattr(composition_root, "recover_pending_tasks", fake_recover_pending_tasks)
    monkeypatch.setattr(composition_root, "process_landing_task", fake_process_task)

    with TestClient(app):
        assert len(recovery_callbacks) == 1
        assert processed.wait(timeout=3), "composition did not schedule recovered Landing task"
