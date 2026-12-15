"""Guest-to-principal conversion trust-boundary and transaction tests."""
import uuid

from fastapi.testclient import TestClient

from app.config import settings
from app.db import SessionLocal
from app.guest_models import GuestSession, GuestTrial, GuestTrialConversion, GuestTrialRecord
from app.main import app
from app.models import Resource, UserIdentity
from app.security import issue_principal_token


def _guest(client):
    created = client.post("/api/v1/guest-trials")
    assert created.status_code == 201, created.text
    body = created.json()
    return body, {"X-Guest-Authorization": f"Guest {body['session_token']}"}


def _principal(monkeypatch):
    monkeypatch.setattr(settings, "principal_token_secret", "phase-five-test-secret-" + "P" * 32)
    user_id = "phase5-" + uuid.uuid4().hex
    with SessionLocal() as db:
        db.add(UserIdentity(id=user_id, handle=user_id, display_name="Conversion Test"))
        db.commit()
    token = issue_principal_token(user_id)
    return user_id, {"Authorization": f"Bearer {token}"}


def _start(client, guest_headers, principal_headers, key=None):
    return client.post(
        "/api/v1/guest-trials/conversions",
        headers={**guest_headers, **principal_headers},
        json={"idempotency_key": key or ("phase5-" + uuid.uuid4().hex)},
    )


def test_guest_conversion_requires_both_independent_credentials(monkeypatch):
    _principal_id, principal_headers = _principal(monkeypatch)
    with TestClient(app) as client:
        _guest_body, guest_headers = _guest(client)
        assert _start(client, {}, principal_headers).status_code == 401
        assert _start(client, guest_headers, {}).status_code == 401
        assert _start(client, guest_headers, principal_headers).status_code == 201


def test_guest_conversion_never_accepts_implicit_local_or_master_principal(monkeypatch):
    _principal_id, principal_headers = _principal(monkeypatch)
    monkeypatch.setattr(settings, "environment", "test")
    monkeypatch.setattr(settings, "api_token", "M" * 48)
    with TestClient(app) as client:
        _guest_body, guest_headers = _guest(client)
        # Missing Authorization must not inherit require_local_access' test fallback.
        assert _start(client, guest_headers, {}).status_code == 401
        # The administrative master credential is not a registered principal session.
        master_headers = {"Authorization": f"Bearer {settings.api_token}"}
        assert _start(client, guest_headers, master_headers).status_code == 401
        # A genuine principal token continues to work with the same strict dependency.
        assert _start(client, guest_headers, principal_headers).status_code == 201


def test_guest_conversion_transfers_only_allowlisted_notes_and_revokes_guest(monkeypatch):
    principal_id, principal_headers = _principal(monkeypatch)
    with TestClient(app) as client:
        guest_body, guest_headers = _guest(client)
        normal_guest_headers = {"Authorization": f"Guest {guest_body['session_token']}"}
        note = client.post(
            "/api/v1/guest-trials/data",
            headers=normal_guest_headers,
            json={"record_type": "trial_note", "payload": {"text": "keep this trial note"}},
        )
        assert note.status_code == 201

        started = _start(client, guest_headers, principal_headers)
        assert started.status_code == 201, started.text
        result = client.post(
            f"/api/v1/guest-trials/conversions/{started.json()['conversion_id']}/confirm",
            headers={**guest_headers, **principal_headers},
            json={"challenge": started.json()["challenge"]},
        )
        assert result.status_code == 200, result.text
        payload = result.json()
        assert payload["converted"] is True
        assert payload["imported_count"] == 1
        with SessionLocal() as db:
            imported = db.get(Resource, payload["resource_id"])
            assert imported.owner_id == principal_id
            assert imported.resource_type == "guest_trial_import"
            assert imported.payload["records"][0]["payload"]["text"] == "keep this trial note"
            guest = db.get(GuestTrial, guest_body["guest_id"])
            assert guest.status == "converted"
            session = db.query(GuestSession).filter_by(guest_id=guest_body["guest_id"]).one()
            assert session.revoked_at is not None
            assert db.query(GuestTrialRecord).filter_by(guest_id=guest_body["guest_id"]).count() == 0
        assert client.get(
            "/api/v1/guest-trials/me", headers=normal_guest_headers
        ).status_code == 401


def test_invalid_conversion_challenge_transfers_nothing(monkeypatch):
    _principal_id, principal_headers = _principal(monkeypatch)
    with TestClient(app) as client:
        guest_body, guest_headers = _guest(client)
        normal_guest_headers = {"Authorization": f"Guest {guest_body['session_token']}"}
        note = client.post(
            "/api/v1/guest-trials/data",
            headers=normal_guest_headers,
            json={"record_type": "trial_note", "payload": {"text": "stay private"}},
        )
        assert note.status_code == 201
        started = _start(client, guest_headers, principal_headers)
        conversion_id = started.json()["conversion_id"]
        invalid = client.post(
            f"/api/v1/guest-trials/conversions/{conversion_id}/confirm",
            headers={**guest_headers, **principal_headers},
            json={"challenge": "x" * 40},
        )
        assert invalid.status_code == 400
        with SessionLocal() as db:
            conversion = db.get(GuestTrialConversion, conversion_id)
            assert conversion.status == "pending"
            assert db.query(GuestTrialRecord).filter_by(guest_id=guest_body["guest_id"]).count() == 1
            assert db.query(Resource).filter_by(owner_id=_principal_id, resource_type="guest_trial_import").count() == 0


def test_conversion_is_bound_to_original_principal_and_idempotency_key(monkeypatch):
    principal_id, principal_headers = _principal(monkeypatch)
    _other_id, other_headers = _principal(monkeypatch)
    with TestClient(app) as client:
        guest_body, guest_headers = _guest(client)
        key = "phase5-idempotency-" + uuid.uuid4().hex
        started = _start(client, guest_headers, principal_headers, key)
        assert started.status_code == 201
        duplicate = _start(client, guest_headers, principal_headers, key)
        assert duplicate.status_code == 409
        wrong_principal = client.post(
            f"/api/v1/guest-trials/conversions/{started.json()['conversion_id']}/confirm",
            headers={**guest_headers, **other_headers},
            json={"challenge": started.json()["challenge"]},
        )
        assert wrong_principal.status_code == 404
        with SessionLocal() as db:
            assert db.get(GuestTrial, guest_body["guest_id"]).status == "active"
            assert db.get(UserIdentity, principal_id) is not None
