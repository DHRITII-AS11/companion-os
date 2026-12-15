"""Phase 4 integration checks for the real Chat 00 application composition.

These tests mount no substitute FastAPI app: requests pass through the actual
application router, principal dependency and WS-03 Landing endpoints.
"""
from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.db import SessionLocal
from app.main import app
from app.models import Resource, UserIdentity
from app.security import issue_principal_token


def _seed_identity(identity_id: str) -> None:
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


def test_real_application_composition_exposes_landing_and_enforces_principal_boundary():
    owner_id = f"ws07-p4-owner-{uuid.uuid4().hex}"
    other_id = f"ws07-p4-other-{uuid.uuid4().hex}"
    _seed_identity(owner_id)
    _seed_identity(other_id)
    owner_token = issue_principal_token(owner_id)
    other_token = issue_principal_token(other_id)

    try:
        # Assert the central app—not a test-only FastAPI instance—owns these routes.
        route_paths = {route.path for route in app.routes if hasattr(route, "path")}
        assert "/api/v1/landing/session" in route_paths
        assert "/api/v1/landing/conversations" in route_paths
        assert "/api/v1/landing/tasks/{task_id}" in route_paths

        with TestClient(app) as client:
            unauthenticated = client.get("/api/v1/landing/session")
            assert unauthenticated.status_code == 401

            # A guest credential is not silently promoted to a principal.
            guest_credential = client.get(
                "/api/v1/landing/session",
                headers={"Authorization": "Guest phase4-not-a-principal"},
            )
            assert guest_credential.status_code == 401

            owner_headers = {"Authorization": f"Bearer {owner_token}"}
            other_headers = {"Authorization": f"Bearer {other_token}"}

            session = client.get("/api/v1/landing/session", headers=owner_headers)
            assert session.status_code == 200, session.text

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
    finally:
        _cleanup_identities(owner_id, other_id)
