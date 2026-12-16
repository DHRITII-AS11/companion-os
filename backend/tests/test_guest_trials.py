"""Guest trial lifecycle, trust-boundary and atomic quota tests."""
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.config import settings
from app.db import SessionLocal
from app.guest_models import GuestQuota, GuestSession, GuestTrial
from app.guest_trial_routes import consume_guest_interaction, is_guest_session_active, require_guest_access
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


def test_guest_trial_records_are_isolated_between_guest_identities():
    with TestClient(app) as client:
        guest_a, headers_a = _create_guest(client)
        _guest_b, headers_b = _create_guest(client)
        created = client.post(
            "/api/v1/guest-trials/data",
            headers=headers_a,
            json={"record_type": "trial_note", "payload": {"text": "private trial note"}},
        )
        assert created.status_code == 201
        record_id = created.json()["id"]

        own_list = client.get("/api/v1/guest-trials/data", headers=headers_a)
        assert [item["id"] for item in own_list.json()["items"]] == [record_id]
        other_list = client.get("/api/v1/guest-trials/data", headers=headers_b)
        assert other_list.json()["items"] == []
        assert client.get(
            f"/api/v1/guest-trials/data/{record_id}", headers=headers_b
        ).status_code == 404
        assert client.get(
            f"/api/v1/guest-trials/data/{record_id}", headers=headers_a
        ).json()["payload"] == {"text": "private trial note"}


def test_guest_trial_record_writes_consume_server_side_quota(monkeypatch):
    monkeypatch.setattr(settings, "guest_trial_interaction_limit", 1)
    with TestClient(app) as client:
        _guest, headers = _create_guest(client)
        first = client.post(
            "/api/v1/guest-trials/data",
            headers=headers,
            json={"record_type": "trial_note", "payload": {"text": "first"}},
        )
        assert first.status_code == 201
        second = client.post(
            "/api/v1/guest-trials/data",
            headers=headers,
            json={"record_type": "trial_note", "payload": {"text": "second"}},
        )
        assert second.status_code == 429
        status = client.get("/api/v1/guest-trials/me", headers=headers)
        assert status.json()["quota"]["remaining"] == 0


def test_guest_trial_record_schema_is_allowlisted_and_bounded():
    with TestClient(app) as client:
        _guest, headers = _create_guest(client)
        invalid_type = client.post(
            "/api/v1/guest-trials/data",
            headers=headers,
            json={"record_type": "memory", "payload": {"text": "not allowed"}},
        )
        assert invalid_type.status_code == 422
        oversized = client.post(
            "/api/v1/guest-trials/data",
            headers=headers,
            json={"record_type": "trial_note", "payload": {"text": "x" * 9000}},
        )
        assert oversized.status_code == 422


def test_guest_trial_record_crud_is_guest_scoped():
    with TestClient(app) as client:
        _guest, headers = _create_guest(client)
        created = client.post(
            "/api/v1/guest-trials/data",
            headers=headers,
            json={"record_type": "trial_note", "payload": {"text": "temporary"}},
        )
        record_id = created.json()["id"]
        updated = client.put(
            f"/api/v1/guest-trials/data/{record_id}",
            headers=headers,
            json={"record_type": "trial_note", "payload": {"text": "updated"}},
        )
        assert updated.status_code == 200
        assert updated.json()["payload"]["text"] == "updated"
        assert client.delete(
            f"/api/v1/guest-trials/data/{record_id}", headers=headers
        ).json() == {"deleted": True}
        assert client.get(
            f"/api/v1/guest-trials/data/{record_id}", headers=headers
        ).status_code == 404


def test_guest_resolver_returns_non_secret_worker_binding_and_revalidates_session():
    from starlette.requests import Request

    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        request = Request({
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/test",
            "raw_path": b"/test",
            "query_string": b"",
            "headers": [],
            "client": ("testclient", 123),
            "server": ("testserver", 80),
        })
        with SessionLocal() as db:
            context = require_guest_access(
                request, authorization=guest_headers["Authorization"], db=db
            )
            assert context["guest_id"] == payload["guest_id"]
            assert context["session_id"]
            assert context["session_expires_at"] is not None
            assert context["retention_until"] is not None
            assert is_guest_session_active(
                db,
                guest_id=context["guest_id"],
                session_id=context["session_id"],
            ) is True

            session = db.get(GuestSession, context["session_id"])
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
            assert is_guest_session_active(
                db,
                guest_id=context["guest_id"],
                session_id=context["session_id"],
            ) is False


def test_guest_worker_binding_rejects_revoked_or_expired_trial():
    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        with SessionLocal() as db:
            session = db.query(GuestSession).filter_by(
                guest_id=payload["guest_id"]
            ).one()
            session_id = session.id
            guest = db.get(GuestTrial, payload["guest_id"])
            assert is_guest_session_active(
                db, guest_id=guest.id, session_id=session_id
            ) is True
            guest.status = "revoked"
            db.commit()
            assert is_guest_session_active(
                db, guest_id=guest.id, session_id=session_id
            ) is False

            guest.status = "active"
            guest.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            db.commit()
            assert is_guest_session_active(
                db, guest_id=guest.id, session_id=session_id
            ) is False


def test_guest_quota_rolls_back_with_rejected_work():
    with TestClient(app) as client:
        payload, _headers = _create_guest(client)
        with SessionLocal() as db:
            assert consume_guest_interaction(db, payload["guest_id"], 1) is True
            db.rollback()
        with SessionLocal() as db:
            quota = db.get(GuestQuota, payload["guest_id"])
            assert quota.interactions_used == 0


def test_landing_guest_session_is_composed_with_real_resolver_and_revocation():
    """Exercise Chat 06 auth -> Chat 03 actor adapter through the real app root."""
    with TestClient(app) as client:
        payload, guest_headers = _create_guest(client)
        response = client.get("/api/v1/landing/guest/session", headers=guest_headers)
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        assert data["actor"] == {
            "kind": "guest_trial_user",
            "guest_id": payload["guest_id"],
            "guest_session_id": data["actor"]["guest_session_id"],
            "principal_id": None,
        }
        assert data["actor"]["guest_session_id"]
        assert data["landing_access"] == "identity_only"
        assert data["policy"]["model_access"] is False
        assert data["policy"]["requests_per_session"] == 0
        assert data["policy"]["tools"] is False
        assert data["policy"]["agents"] is False
        assert data["policy"]["file_uploads"] is False
        assert data["policy"]["external_integrations"] is False

        revoked = client.delete("/api/v1/guest-trials/me", headers=guest_headers)
        assert revoked.status_code == 200, revoked.text
        denied = client.get("/api/v1/landing/guest/session", headers=guest_headers)
        assert denied.status_code == 401
