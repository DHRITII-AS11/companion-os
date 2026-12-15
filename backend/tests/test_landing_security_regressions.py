"""Focused security regressions for principal-token trust boundaries.

These tests exercise signed-but-invalid claims as well as signature tampering.
They deliberately test the verifier directly so failures are attributable to
claim validation rather than route setup or database fixtures.
"""
import hashlib
import hmac
import json

import pytest
from fastapi import HTTPException

from app import security


SECRET = "phase-seven-test-signing-secret-" + ("S" * 24)
NOW = 1_800_000_100


def _signed_token(claim_overrides=None, header_overrides=None):
    claims = {
        "sub": "user-123",
        "ver": 1,
        "iat": NOW - 100,
        "nbf": NOW - 100,
        "exp": NOW + 500,
        "iss": "companion-os",
        "aud": "companion-os-api",
    }
    claims.update(claim_overrides or {})
    header = {"alg": "HS256", "typ": "COS"}
    header.update(header_overrides or {})

    def encode(value):
        raw = json.dumps(value, separators=(",", ":"), sort_keys=True).encode()
        import base64
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    first, second = encode(header), encode(claims)
    signing_input = f"{first}.{second}".encode("ascii")
    signature = hmac.new(SECRET.encode(), signing_input, hashlib.sha256).digest()
    import base64
    third = base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
    return f"{first}.{second}.{third}"


@pytest.fixture(autouse=True)
def principal_secret(monkeypatch):
    monkeypatch.setattr(security.settings, "principal_token_secret", SECRET)


@pytest.mark.parametrize(
    "overrides",
    [
        {"ver": True},
        {"ver": -1},
        {"iat": True},
        {"nbf": NOW + 1},
        {"exp": NOW},
        {"exp": NOW - 1},
        {"exp": NOW + 2_592_001},
        {"nbf": NOW + 600, "exp": NOW + 500},
        {"iss": "attacker-controlled-issuer"},
        {"aud": "another-service"},
        {"sub": ""},
        {"sub": "u" * 65},
    ],
)
def test_verifier_rejects_validly_signed_but_invalid_claims(overrides):
    token = _signed_token(overrides)
    with pytest.raises(HTTPException) as error:
        security.verify_principal_token(token, now=NOW)
    assert error.value.status_code == 401
    assert error.value.detail == "Invalid or expired bearer token"


@pytest.mark.parametrize(
    "header",
    [
        {"alg": "none"},
        {"alg": "HS512"},
        {"typ": "JWT"},
        {"kid": "untrusted-key-selector"},
    ],
)
def test_verifier_rejects_unsupported_or_extended_headers(header):
    with pytest.raises(HTTPException) as error:
        security.verify_principal_token(_signed_token(header_overrides=header), now=NOW)
    assert error.value.status_code == 401


def test_verifier_rejects_malformed_segment_count_and_bad_signature():
    valid = _signed_token()
    with pytest.raises(HTTPException):
        security.verify_principal_token(valid + ".extra", now=NOW)

    first, second, third = valid.split(".")
    replacement = "A" if third[0] != "A" else "B"
    with pytest.raises(HTTPException):
        security.verify_principal_token(f"{first}.{second}.{replacement + third[1:]}", now=NOW)


def test_verifier_accepts_boundary_valid_claims():
    token = _signed_token({"ver": 0, "iat": NOW - 30, "nbf": NOW - 30, "exp": NOW + 60})
    claims = security.verify_principal_token(token, now=NOW)
    assert claims["sub"] == "user-123"
    assert claims["ver"] == 0
