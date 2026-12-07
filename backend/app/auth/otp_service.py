"""Secure OTP primitives and interchangeable SMS delivery for Companion OS.

OTP generation, hashing, expiry and verification are owned by this Python service.
Production SMS delivery uses a configurable HTTP adapter; development logs are
explicitly restricted to non-production environments.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import urllib.request
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from app.config import settings

logger = logging.getLogger("companion.auth.otp")
OTP_TTL_SECONDS = 300
RESET_GRANT_TTL_SECONDS = 600
MAX_OTP_ATTEMPTS = 5
RESEND_COOLDOWN_SECONDS = 60


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_otp(challenge_id: str, otp: str) -> str:
    key = settings.principal_token_secret.encode("utf-8")
    return hmac.new(key, f"companion-otp:v1:{challenge_id}:{otp}".encode(), hashlib.sha256).hexdigest()


def hash_reset_token(token: str) -> str:
    key = settings.principal_token_secret.encode("utf-8")
    return hmac.new(key, f"companion-reset:v1:{token}".encode(), hashlib.sha256).hexdigest()


def phone_lookup(phone_e164: str) -> str:
    key = (settings.phone_encryption_secret or settings.principal_token_secret).encode("utf-8")
    return hmac.new(key, f"companion-phone:v1:{phone_e164}".encode(), hashlib.sha256).hexdigest()


def encrypt_phone(phone_e164: str) -> str:
    from cryptography.fernet import Fernet
    key = hashlib.sha256((settings.phone_encryption_secret or settings.principal_token_secret).encode("utf-8") + b":phone-encryption:v1").digest()
    import base64
    return Fernet(base64.urlsafe_b64encode(key)).encrypt(phone_e164.encode()).decode()


def decrypt_phone(ciphertext: str) -> str:
    from cryptography.fernet import Fernet
    import base64
    key = hashlib.sha256((settings.phone_encryption_secret or settings.principal_token_secret).encode("utf-8") + b":phone-encryption:v1").digest()
    return Fernet(base64.urlsafe_b64encode(key)).decrypt(ciphertext.encode()).decode()


def deliver_sms(phone_e164: str, message: str) -> None:
    """Deliver via configured SMS gateway; never claims delivery without a provider."""
    endpoint = settings.sms_delivery_url.strip()
    token = settings.sms_delivery_token.strip()
    if endpoint and token:
        if not endpoint.startswith("https://"):
            raise HTTPException(status_code=503, detail="SMS gateway must use HTTPS.")
        payload = json.dumps({"to": phone_e164, "message": message}).encode()
        request = urllib.request.Request(
            endpoint, data=payload, method="POST",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                if not response.geturl().startswith("https://"):
                    raise RuntimeError("SMS gateway redirected to a non-HTTPS URL")
                if not 200 <= response.status < 300:
                    raise RuntimeError(f"SMS gateway returned HTTP {response.status}")
            return
        except Exception as exc:
            logger.error("SMS delivery failed (%s)", type(exc).__name__)
            raise HTTPException(status_code=503, detail="SMS delivery is temporarily unavailable.") from exc

    if settings.environment.lower() in {"development", "test"}:
        logger.warning("Development-only OTP for %s: %s", phone_e164[-4:].rjust(len(phone_e164), "*"), message)
        return
    raise HTTPException(status_code=503, detail="SMS delivery is not configured. Contact the administrator.")


def new_challenge(challenge_id: str, otp: str) -> tuple[str, datetime]:
    return hash_otp(challenge_id, otp), utc_now() + timedelta(seconds=OTP_TTL_SECONDS)
