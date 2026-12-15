"""WS-07 public-boundary integration checks for Chat 06 guest-owned trial data.

The tests exercise the real mounted guest router and database. They add
adversarial caller-controlled ownership cases beyond the producer's CRUD tests.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.guest_models import GuestTrial
from app.main import app


@pytest.fixture
def guest_clients():
    created_ids: list[str] = []
    with TestClient(app) as client:
        def create_guest():
            response = client.post("/api/v1/guest-trials")
            assert response.status_code == 201, response.text
            payload = response.json()
            created_ids.append(payload["guest_id"])
            return payload, {"Authorization": f"Guest {payload['session_token']}"}

        try:
            yield client, create_guest
        finally:
            with SessionLocal() as db:
                for guest_id in created_ids:
                    guest = db.get(GuestTrial, guest_id)
                    if guest is not None:
                        db.delete(guest)
                db.commit()


def test_guest_cannot_choose_record_owner_or_smuggle_principal_authority(guest_clients):
    client, create_guest = guest_clients
    _guest, headers = create_guest()

    forged = client.post(
        "/api/v1/guest-trials/data",
        headers=headers,
        json={
            "record_type": "trial_note",
            "payload": {"text": "must remain guest-owned"},
            "guest_id": "attacker-selected-owner",
            "owner_id": "registered-principal",
            "principal_id": "registered-principal",
            "permissions": ["*"],
        },
    )
    assert forged.status_code == 422

    principal_only = client.get(
        "/api/v1/guest-trials/data",
        headers={"Authorization": "Bearer not-a-guest-token"},
    )
    assert principal_only.status_code == 401


def test_guest_cannot_read_update_or_delete_another_guests_record(guest_clients):
    client, create_guest = guest_clients
    _owner, owner_headers = create_guest()
    _other, other_headers = create_guest()

    created = client.post(
        "/api/v1/guest-trials/data",
        headers=owner_headers,
        json={"record_type": "trial_note", "payload": {"text": "owner-only"}},
    )
    assert created.status_code == 201, created.text
    record_id = created.json()["id"]

    assert client.get(
        f"/api/v1/guest-trials/data/{record_id}", headers=other_headers
    ).status_code == 404
    assert client.put(
        f"/api/v1/guest-trials/data/{record_id}",
        headers=other_headers,
        json={"record_type": "trial_note", "payload": {"text": "overwrite"}},
    ).status_code == 404
    assert client.delete(
        f"/api/v1/guest-trials/data/{record_id}", headers=other_headers
    ).status_code == 404

    owner_read = client.get(
        f"/api/v1/guest-trials/data/{record_id}", headers=owner_headers
    )
    assert owner_read.status_code == 200
    assert owner_read.json()["payload"] == {"text": "owner-only"}


def test_revoked_guest_cannot_continue_using_trial_data_endpoints(guest_clients):
    client, create_guest = guest_clients
    _guest, headers = create_guest()

    created = client.post(
        "/api/v1/guest-trials/data",
        headers=headers,
        json={"record_type": "trial_note", "payload": {"text": "ephemeral"}},
    )
    assert created.status_code == 201, created.text

    revoked = client.delete("/api/v1/guest-trials/me", headers=headers)
    assert revoked.status_code == 200

    assert client.get("/api/v1/guest-trials/data", headers=headers).status_code == 401
    assert client.get(
        f"/api/v1/guest-trials/data/{created.json()['id']}", headers=headers
    ).status_code == 401
    assert client.post(
        "/api/v1/guest-trials/data",
        headers=headers,
        json={"record_type": "trial_note", "payload": {"text": "after revoke"}},
    ).status_code == 401
