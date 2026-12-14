"""Regression coverage for browser-bound trusted-device password recovery."""
import base64

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
import pytest
from pydantic import ValidationError
from fastapi.testclient import TestClient

from app.config import settings
from app.db import SessionLocal
from app.main import app
from app.models import AccountCredential, TrustedDevice, UserIdentity
from app.security import issue_principal_token
from app.trusted_device_routes import RegisterBody, LoginBody, ResetBody, password_hash, password_check


def test_recovery_authorization_is_encrypted_for_browser_and_delivered_once(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    owner_id = "recovery-owner"
    device_id = "android-device-0001"
    device_keys = ec.generate_private_key(ec.SECP256R1())
    public_der = device_keys.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    with SessionLocal() as db:
        db.add(UserIdentity(id=owner_id, handle="cos-recovery123", display_name="Recovery Owner"))
        db.flush()
        db.add(AccountCredential(owner_id=owner_id, password_hash=password_hash("Old" + "Password" + "1" * 12),
                                 phone_number="+911234567890", phone_verified=False))
        db.add(TrustedDevice(id="trusted-device-row", owner_id=owner_id, device_id=device_id,
                             name="Test Android", public_key=base64.b64encode(public_der).decode(),
                             status="active"))
        db.commit()

    browser_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    browser_public_der = browser_key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    browser_public_b64 = base64.b64encode(browser_public_der).decode()
    poll_secret = __import__("secrets").token_urlsafe(32)
    token = issue_principal_token(owner_id)
    headers = {"Authorization": f"Bearer {token}"}

    with TestClient(app) as client:
        started = client.post("/api/v1/identity/recovery", json={
            "companion_id": "COS-RECOVERY123", "browser_public_key": browser_public_b64,
            "browser_poll_secret": poll_secret,
        })
        assert started.status_code == 202, started.text
        unknown = client.post("/api/v1/identity/recovery", json={
            "companion_id": "COS-UNKNOWN0000",
            "browser_public_key": browser_public_b64,
            "browser_poll_secret": "A" * 43,
        })
        assert unknown.status_code == started.status_code
        assert unknown.json() == started.json()
        pending = client.get("/api/v1/identity/recovery/pending", headers=headers)
        assert pending.status_code == 200, pending.text
        challenge = pending.json()["challenges"][0]
        payload = challenge["signature_payload"].encode()
        signature = device_keys.sign(payload, ec.ECDSA(hashes.SHA256()))

        approved = client.post("/api/v1/identity/recovery/approve", headers=headers, json={
            "challenge_id": challenge["challenge_id"],
            "device_id": device_id,
            "signature": base64.b64encode(signature).decode(),
        })
        assert approved.status_code == 200, approved.text
        assert approved.json()["approved"] is True
        assert "reset_token" not in approved.json()

        # Replaying the same signed approval must not mint a second reset grant.
        replay_approval = client.post("/api/v1/identity/recovery/approve", headers=headers, json={
            "challenge_id": challenge["challenge_id"],
            "device_id": device_id,
            "signature": base64.b64encode(signature).decode(),
        })
        assert replay_approval.status_code == 410

        wrong_proof = client.post("/api/v1/identity/recovery/result",
                                  json={"browser_poll_secret": "bad-" + "proof-" + "x" * 48})
        assert wrong_proof.status_code == 404

        delivered = client.post("/api/v1/identity/recovery/result",
                                json={"browser_poll_secret": poll_secret})
        assert delivered.status_code == 200, delivered.text
        assert delivered.json()["algorithm"] == "RSA-OAEP-256"
        ciphertext = base64.b64decode(delivered.json()["ciphertext"])
        raw_token = browser_key.decrypt(
            ciphertext,
            padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                         algorithm=hashes.SHA256(),
                         label=b"companion-os-password-reset-v1"),
        ).decode()
        assert len(raw_token) >= 32

        replay = client.post("/api/v1/identity/recovery/result",
                             json={"browser_poll_secret": poll_secret})
        assert replay.status_code == 404

        reset = client.post("/api/v1/identity/password/reset", json={
            "reset_token": raw_token, "new_password": "New" + "Password" + "2" * 12,
        })
        assert reset.status_code == 200, reset.text
        assert reset.json()["sessions_revoked"] is True
        reused = client.post("/api/v1/identity/password/reset", json={
            "reset_token": raw_token, "new_password": "Another" + "Password" + "3" * 12,
        })
        assert reused.status_code == 410

        login = client.post("/api/v1/identity/login", json={
            "companion_id": "COS-RECOVERY123", "password": "New" + "Password" + "2" * 12,
        })
        assert login.status_code == 200, login.text


def test_recovery_rejects_non_rsa_browser_public_key(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    owner_id = "recovery-invalid-key"
    with SessionLocal() as db:
        db.add(UserIdentity(id=owner_id, handle="cos-invalidkey1", display_name="Invalid Key"))
        db.flush()
        db.add(AccountCredential(owner_id=owner_id, password_hash=password_hash("Old" + "Password" + "1" * 12),
                                 phone_number="+911234567890", phone_verified=False))
        db.add(TrustedDevice(id="trusted-invalid-row", owner_id=owner_id, device_id="android-invalid-1",
                             name="Android", public_key="invalid", status="active"))
        db.commit()
    with TestClient(app) as client:
        response = client.post("/api/v1/identity/recovery", json={
            "companion_id": "COS-INVALIDKEY1",
            "browser_public_key": base64.b64encode(b"not-a-public-key" * 30).decode(),
            "browser_poll_secret": __import__("secrets").token_urlsafe(32),
        })
        assert response.status_code == 400



def test_identity_login_rate_limit_is_enforced_before_account_lookup(monkeypatch):
    from app import trusted_device_routes

    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "api_token", "")
    monkeypatch.setattr(settings, "principal_token_secret", "T" * 48)
    monkeypatch.setattr(trusted_device_routes, "consume_shared_rate_limit", lambda *args: False)

    with TestClient(app) as client:
        response = client.post("/api/v1/identity/login", json={
            "companion_id": "COS-NOT-FOUND",
            "password": "incorrect-password",
        })
    assert response.status_code == 429


@pytest.mark.parametrize("password", ["abcde", "123456789012345"])
def test_identity_password_policy_accepts_five_to_fifteen_characters(password):
    RegisterBody(name="Test User", phone_number="+911234567890", password=password)
    LoginBody(companion_id="COS-ABCDEF123456", password=password)
    ResetBody(reset_token="R" * 40, new_password=password)
    encoded = password_hash(password)
    assert password_check(password, encoded)


@pytest.mark.parametrize("password", ["abcd", "1234567890123456"])
def test_identity_password_policy_rejects_outside_five_to_fifteen_characters(password):
    with pytest.raises(ValidationError):
        RegisterBody(name="Test User", phone_number="+911234567890", password=password)
    with pytest.raises(ValidationError):
        LoginBody(companion_id="COS-ABCDEF123456", password=password)
    with pytest.raises(ValidationError):
        ResetBody(reset_token="R" * 40, new_password=password)
