"""Guest trial lifecycle, trust-boundary and atomic quota tests."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.config import settings
from app.db import SessionLocal
from app.guest_models import GuestQuota, GuestSession, GuestTrial
from app.guest_trial_routes import consume_guest_interaction
from app.main import app
from app.models import UserIdentity
from app.security import issue_principal_token


def _create_guest(client):
    response = client.post("/api/v1/guest-trials")
    assert response.status_code == 201
    payload = response.json()
    return payload, {"Authorization": f"Guest {payload['session_token']}"}


def test_guest_trial_is_separate_from_registered_principal(monkeypatch):
    monkeypatch.setattr(settings, "guest_trial_interaction_limit", 2)
    with SessionLocal() as db:
        db.add(UserIdentity(id="guest-boundary-user", handle="guest-boundary-user", display_name="Registered"))
        db.commit()
    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        guest_me = client.get("/api/v1/guest-trials/me", headers=guest_headers)
        assert guest_me.status_code == 200
        assert guest_me.json()["guest_id"] == payload["guest_id"]
        assert guest_me.json()["quota"]["remaining"] == 2

        principal_token = issue_principal_token("guest-boundary-user")
        assert client.get(
            "/api/v1/guest-trials/me",
            headers={"Authorization": f"Bearer {principal_token}"},
        ).status_code == 401
        assert client.get(
            "/api/v1/status",
            headers=guest_headers,
        ).status_code == 401


def test_guest_quota_consumption_is_atomic_and_never_exceeds_limit(monkeypatch):
    # Trial creation snapshots the configured limit into the new GuestQuota row.
    # Set the policy in this test rather than relying on another test's fixture.
    monkeypatch.setattr(settings, "guest_trial_interaction_limit", 2)
    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        with SessionLocal() as db:
            assert consume_guest_interaction(db, payload["guest_id"], 1) is True
            db.commit()
            assert consume_guest_interaction(db, payload["guest_id"], 1) is True
            db.commit()
            assert consume_guest_interaction(db, payload["guest_id"], 1) is False
            db.rollback()
        response = client.get("/api/v1/guest-trials/me", headers=guest_headers)
        assert response.json()["quota"]["remaining"] == 0


def test_guest_session_revocation_invalidates_session():
    with TestClient(app) as client:
        _payload, guest_headers = _create_guest(client)
        assert client.delete("/api/v1/guest-trials/me", headers=guest_headers).status_code == 200
        assert client.get("/api/v1/guest-trials/me", headers=guest_headers).status_code == 401


def test_guest_session_expiry_is_enforced():
    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        with SessionLocal() as db:
            guest = db.get(GuestTrial, payload["guest_id"])
            session = db.query(GuestSession).filter_by(guest_id=payload["guest_id"]).one()
            expired = datetime.now(timezone.utc) - timedelta(seconds=1)
            guest.expires_at = expired
            session.expires_at = expired
            db.commit()
        assert client.get("/api/v1/guest-trials/me", headers=guest_headers).status_code == 401


def test_guest_token_is_not_persisted_in_plaintext():
    with TestClient(app) as client:
        payload, _headers = _create_guest(client)
        with SessionLocal() as db:
            session = db.query(GuestSession).filter_by(guest_id=payload["guest_id"]).one()
            assert session.token_hash != payload["session_token"]
            assert len(session.token_hash) == 64


def test_guest_quota_units_are_validated():
    with TestClient(app) as client:
        payload, _headers = _create_guest(client)
        with SessionLocal() as db:
            import pytest
            with pytest.raises(ValueError):
                consume_guest_interaction(db, payload["guest_id"], 0)
