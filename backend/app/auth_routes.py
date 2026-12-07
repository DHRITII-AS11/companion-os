"""Local principal provisioning and token issuance endpoints."""
import hmac
import secrets
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.config import settings
from app.db import get_db
from app.models import UserIdentity
from app.security import issue_principal_token, require_local_access

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


class PrincipalProvisionInput(BaseModel):
    handle: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
    display_name: str = Field(min_length=1, max_length=120)

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Display name must contain a visible character")
        return normalized


@router.post("/principals", status_code=201)
def provision_principal(body: PrincipalProvisionInput, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    """Provision a principal only with the configured master API token."""
    if settings.api_token and len(settings.api_token) < 32:
        raise HTTPException(status_code=503, detail="API_TOKEN must contain at least 32 characters")
    if settings.api_token and len(settings.principal_token_secret) >= 32 and hmac.compare_digest(settings.api_token, settings.principal_token_secret):
        raise HTTPException(status_code=503, detail="API_TOKEN and PRINCIPAL_TOKEN_SECRET must be distinct")
    if not settings.api_token or not authorization or not hmac.compare_digest(authorization, f"Bearer {settings.api_token}"):
        raise HTTPException(status_code=403, detail="Master provisioning credential required")
    if len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="PRINCIPAL_TOKEN_SECRET must be configured with at least 32 characters")
    handle = body.handle.casefold()
    if handle == "local":
        raise HTTPException(status_code=409, detail="The legacy local identity is reserved")
    if db.scalar(select(UserIdentity).where(UserIdentity.handle == handle)):
        raise HTTPException(status_code=409, detail="Handle already exists")
    identity = UserIdentity(id=secrets.token_urlsafe(24), handle=handle, display_name=body.display_name, is_active=True)
    db.add(identity)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Handle already exists") from exc
    # Learner-specific Academy progress must be provisioned in this principal's
    # ownership context, never as ownerless shared catalogue data.
    db.info["principal_id"] = identity.id
    try:
        from app.academy import seed_academy
        seed_academy(db)
        from app.bootstrap import seed_personal_workspace
        seed_personal_workspace(db, identity.id)
    finally:
        db.info.pop("principal_id", None)
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "handle": identity.handle, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}


@router.get("/me")
def current_principal(principal=Depends(require_local_access)):
    """Return the authenticated principal's non-secret session identity."""
    return {
        "user_id": principal["user_id"],
        "handle": principal["handle"],
        "display_name": principal["display_name"],
        "legacy_local": principal["legacy_local"],
    }


@router.post("/logout")
def revoke_current_sessions(principal=Depends(require_local_access), db: Session = Depends(get_db)):
    identity = db.get(UserIdentity, principal["user_id"])
    if identity is None or not identity.is_active:
        raise HTTPException(status_code=401, detail="Principal is inactive or unknown")
    identity.token_version += 1
    db.commit()
    return {"revoked": True, "message": "All previously issued principal tokens are now invalid."}


class PrincipalTokenRotateInput(BaseModel):
    handle: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")


@router.post("/tokens/rotate")
def rotate_principal_token(body: PrincipalTokenRotateInput,
                           authorization: str | None = Header(default=None),
                           db: Session = Depends(get_db)):
    """Reissue a principal token using the separate master provisioning credential."""
    if not settings.api_token or not authorization or not hmac.compare_digest(
        authorization, f"Bearer {settings.api_token}"
    ):
        raise HTTPException(status_code=403, detail="Master provisioning credential required")
    if len(settings.api_token) < 32 or len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Secure API and principal-token secrets must be configured")
    if hmac.compare_digest(settings.api_token, settings.principal_token_secret):
        raise HTTPException(status_code=503, detail="API_TOKEN and PRINCIPAL_TOKEN_SECRET must be distinct")
    identity = db.scalar(select(UserIdentity).where(UserIdentity.handle == body.handle.casefold()))
    if identity is None or not identity.is_active:
        raise HTTPException(status_code=404, detail="Active principal not found")
    identity.token_version += 1
    db.commit()
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "handle": identity.handle, "access_token": token,
            "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds,
            "revoked_previous_tokens": True}


# Email/password authentication
import base64
import hashlib
import re
from app.auth_models import UserCredential, AuthOTPChallenge

_PASSWORD_ITERATIONS = 310_000
_EMAIL_PATTERN = re.compile(r"^[^@ ]{1,64}@[^@ .]+(?:[.][^@ .]+)+$")


class EmailPasswordRegisterInput(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if any(character.isspace() for character in normalized) or not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Enter a valid email address")
        return normalized


class EmailPasswordLoginInput(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if any(character.isspace() for character in normalized) or not _EMAIL_PATTERN.fullmatch(normalized):
            raise ValueError("Enter a valid email address")
        return normalized


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS)
    return chr(36).join(["pbkdf2_sha256", str(_PASSWORD_ITERATIONS),
                         base64.urlsafe_b64encode(salt).decode("ascii"),
                         base64.urlsafe_b64encode(digest).decode("ascii")])


def _verify_password(password: str, encoded: str | None) -> bool:
    fallback_salt = b"CompanionOS-auth!"
    if not encoded:
        hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), fallback_salt, _PASSWORD_ITERATIONS)
        return False
    try:
        algorithm, iterations, salt_text, digest_text = encoded.split(chr(36), 3)
        if algorithm != "pbkdf2_sha256":
            return False
        rounds = int(iterations)
        if rounds < 100_000 or rounds > 1_000_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


def _finish_account_setup(db: Session, identity: UserIdentity) -> None:
    db.info["principal_id"] = identity.id
    try:
        from app.academy import seed_academy
        seed_academy(db)
        from app.bootstrap import seed_personal_workspace
        seed_personal_workspace(db, identity.id)
    finally:
        db.info.pop("principal_id", None)


@router.post("/register", status_code=201)
def register_with_email(body: EmailPasswordRegisterInput, db: Session = Depends(get_db)):
    """Create an account with an email address and password; no master key is exposed."""
    if len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Account authentication is not configured")
    if db.scalar(select(UserCredential).where(UserCredential.email == body.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")
    identity = UserIdentity(
        id=secrets.token_urlsafe(24),
        handle="user-" + secrets.token_hex(8),
        display_name=body.email.split("@", 1)[0][:120],
        is_active=True,
    )
    db.add(identity)
    db.flush()
    db.add(UserCredential(user_id=identity.id, email=body.email, password_hash=_hash_password(body.password)))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.") from exc
    _finish_account_setup(db, identity)
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "email": body.email, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer",
            "expires_in": settings.principal_token_ttl_seconds}


@router.post("/login")
def login_with_email(body: EmailPasswordLoginInput, db: Session = Depends(get_db)):
    """Authenticate an email/password account and issue a principal bearer token."""
    credential = db.scalar(select(UserCredential).where(UserCredential.email == body.email))
    if credential is None:
        _verify_password(body.password, None)
        raise HTTPException(status_code=401, detail="Invalid email or password")
    identity = db.get(UserIdentity, credential.user_id)
    if identity is None or not identity.is_active or not _verify_password(body.password, credential.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "email": credential.email, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer",
            "expires_in": settings.principal_token_ttl_seconds}


# Companion ID + phone verification authentication
import datetime as _dt
from app.auth.otp_service import (
    generate_otp, hash_otp, hash_reset_token, phone_lookup, encrypt_phone,
    decrypt_phone, deliver_sms, OTP_TTL_SECONDS, RESET_GRANT_TTL_SECONDS,
    MAX_OTP_ATTEMPTS, RESEND_COOLDOWN_SECONDS,
)

_PHONE_PATTERN = re.compile(r"^\\+[1-9][0-9]{7,14}$")


class PhoneRegisterStartInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str = Field(min_length=9, max_length=16)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name is required")
        return value

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str) -> str:
        value = value.strip().replace(" ", "").replace("-", "")
        if not _PHONE_PATTERN.fullmatch(value):
            raise ValueError("Use an international phone number, e.g. +919876543210")
        return value


class CompanionLoginInput(BaseModel):
    companion_id: str = Field(min_length=6, max_length=24)
    password: str = Field(min_length=1, max_length=128)


class OTPVerifyInput(BaseModel):
    challenge_id: str = Field(min_length=20, max_length=64)
    otp: str = Field(pattern=r"^[0-9]{6}$")


class PasswordResetStartInput(BaseModel):
    companion_id: str = Field(min_length=6, max_length=24)


class PasswordResetCompleteInput(BaseModel):
    challenge_id: str = Field(min_length=20, max_length=64)
    reset_token: str = Field(min_length=32, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


def _new_otp_challenge(db: Session, identity: UserIdentity, purpose: str, phone: str) -> str:
    now = _dt.datetime.now(_dt.timezone.utc)
    latest = db.scalar(select(AuthOTPChallenge).where(
        AuthOTPChallenge.user_id == identity.id,
        AuthOTPChallenge.purpose == purpose,
        AuthOTPChallenge.created_at >= now - _dt.timedelta(seconds=RESEND_COOLDOWN_SECONDS),
    ).order_by(AuthOTPChallenge.created_at.desc()))
    if latest:
        raise HTTPException(status_code=429, detail="Please wait before requesting another code.")
    # Invalidate older unused challenges before issuing a replacement.
    for old in db.scalars(select(AuthOTPChallenge).where(
        AuthOTPChallenge.user_id == identity.id,
        AuthOTPChallenge.purpose == purpose,
        AuthOTPChallenge.consumed_at.is_(None),
    )).all():
        old.consumed_at = now
    challenge_id = secrets.token_urlsafe(24)
    otp = generate_otp()
    challenge = AuthOTPChallenge(
        id=challenge_id, user_id=identity.id, purpose=purpose,
        otp_hash=hash_otp(challenge_id, otp),
        expires_at=now + _dt.timedelta(seconds=OTP_TTL_SECONDS),
        created_at=now,
    )
    db.add(challenge)
    db.flush()
    deliver_sms(phone, f"Your Companion OS verification code is {otp}. It expires in 5 minutes. Do not share it.")
    return challenge_id


def _aware(value: _dt.datetime) -> _dt.datetime:
    return value.replace(tzinfo=_dt.timezone.utc) if value.tzinfo is None else value


@router.post("/register/start", status_code=202)
def start_phone_registration(body: PhoneRegisterStartInput, db: Session = Depends(get_db)):
    """Create a pending account and send a one-time phone verification code."""
    if len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Account authentication is not configured.")
    lookup = phone_lookup(body.phone)
    if db.scalar(select(UserCredential).where(UserCredential.phone_lookup == lookup)):
        raise HTTPException(status_code=409, detail="This phone number is already registered. Sign in or recover your account.")
    # Pending registrations are inactive and cannot obtain a session before OTP verification.
    identity = UserIdentity(
        id=secrets.token_urlsafe(24),
        handle="pending-" + secrets.token_hex(8),
        display_name=body.name,
        is_active=False,
    )
    companion_id = "DH-" + secrets.token_hex(5).upper()
    credential = UserCredential(
        user_id=identity.id, companion_id=companion_id,
        phone_ciphertext=encrypt_phone(body.phone), phone_lookup=lookup,
        password_hash=_hash_password(body.password),
    )
    db.add(identity)
    db.add(credential)
    try:
        db.flush()
        challenge_id = _new_otp_challenge(db, identity, "registration", body.phone)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Unable to create this account. Please retry.") from exc
    except Exception:
        db.rollback()
        raise
    return {"challenge_id": challenge_id, "message": "Verification code sent if SMS delivery is available.", "expires_in": OTP_TTL_SECONDS}


class OTPResendInput(BaseModel):
    challenge_id: str = Field(min_length=20, max_length=64)


@router.post("/register/resend", status_code=202)
def resend_registration_otp(body: OTPResendInput, db: Session = Depends(get_db)):
    previous = db.get(AuthOTPChallenge, body.challenge_id)
    if previous is None or previous.purpose != "registration":
        raise HTTPException(status_code=400, detail="Registration challenge is invalid or expired.")
    identity = db.get(UserIdentity, previous.user_id)
    credential = db.get(UserCredential, previous.user_id)
    if identity is None or identity.is_active or credential is None or credential.phone_verified_at is not None or not credential.phone_ciphertext:
        raise HTTPException(status_code=400, detail="Registration challenge is invalid or expired.")
    phone = decrypt_phone(credential.phone_ciphertext)
    try:
        challenge_id = _new_otp_challenge(db, identity, "registration", phone)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"challenge_id": challenge_id, "message": "A new verification code has been sent.", "expires_in": OTP_TTL_SECONDS}


@router.post("/register/verify")
def verify_phone_registration(body: OTPVerifyInput, db: Session = Depends(get_db)):
    challenge = db.get(AuthOTPChallenge, body.challenge_id)
    now = _dt.datetime.now(_dt.timezone.utc)
    if challenge is None or challenge.purpose != "registration" or challenge.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    if _aware(challenge.expires_at) <= now or challenge.attempts >= MAX_OTP_ATTEMPTS:
        challenge.consumed_at = now
        db.commit()
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    challenge.attempts += 1
    if not hmac.compare_digest(challenge.otp_hash, hash_otp(challenge.id, body.otp)):
        if challenge.attempts >= MAX_OTP_ATTEMPTS:
            challenge.consumed_at = now
        db.commit()
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    identity = db.get(UserIdentity, challenge.user_id)
    credential = db.get(UserCredential, challenge.user_id)
    if identity is None or credential is None or not credential.phone_ciphertext:
        db.rollback()
        raise HTTPException(status_code=400, detail="Registration could not be completed.")
    challenge.consumed_at = now
    credential.phone_verified_at = now
    identity.is_active = True
    identity.handle = credential.companion_id.casefold()
    db.commit()
    _finish_account_setup(db, identity)
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "companion_id": credential.companion_id,
            "display_name": identity.display_name, "access_token": token,
            "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}


@router.post("/companion-login")
def login_with_companion_id(body: CompanionLoginInput, db: Session = Depends(get_db)):
    credential = db.scalar(select(UserCredential).where(UserCredential.companion_id == body.companion_id.strip().upper()))
    if credential is None:
        _verify_password(body.password, None)
        raise HTTPException(status_code=401, detail="Invalid Companion ID or password.")
    identity = db.get(UserIdentity, credential.user_id)
    if (identity is None or not identity.is_active or credential.phone_verified_at is None
            or not _verify_password(body.password, credential.password_hash)):
        raise HTTPException(status_code=401, detail="Invalid Companion ID or password.")
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "companion_id": credential.companion_id,
            "display_name": identity.display_name, "access_token": token,
            "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}


@router.post("/password-reset/start", status_code=202)
def start_password_reset(body: PasswordResetStartInput, db: Session = Depends(get_db)):
    """Always return the same public response to avoid account enumeration."""
    credential = db.scalar(select(UserCredential).where(
        UserCredential.companion_id == body.companion_id.strip().upper(),
        UserCredential.phone_verified_at.is_not(None),
    ))
    if credential is not None:
        identity = db.get(UserIdentity, credential.user_id)
        if identity and identity.is_active and credential.phone_ciphertext:
            phone = decrypt_phone(credential.phone_ciphertext)
            try:
                challenge_id = _new_otp_challenge(db, identity, "password_reset", phone)
                db.commit()
            except HTTPException:
                db.rollback()
                # Keep the same response shape for known and unknown accounts.
                challenge_id = None
            return {"message": "If the account is eligible, a verification code has been sent.", "challenge_id": challenge_id, "expires_in": OTP_TTL_SECONDS}
    return {"message": "If the account is eligible, a verification code has been sent.", "challenge_id": secrets.token_urlsafe(24), "expires_in": OTP_TTL_SECONDS}


@router.post("/password-reset/verify")
def verify_password_reset(body: OTPVerifyInput, db: Session = Depends(get_db)):
    challenge = db.get(AuthOTPChallenge, body.challenge_id)
    now = _dt.datetime.now(_dt.timezone.utc)
    if challenge is None or challenge.purpose != "password_reset" or challenge.consumed_at is not None:
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    if _aware(challenge.expires_at) <= now or challenge.attempts >= MAX_OTP_ATTEMPTS:
        challenge.consumed_at = now
        db.commit()
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    challenge.attempts += 1
    if not hmac.compare_digest(challenge.otp_hash, hash_otp(challenge.id, body.otp)):
        if challenge.attempts >= MAX_OTP_ATTEMPTS:
            challenge.consumed_at = now
        db.commit()
        raise HTTPException(status_code=400, detail="Verification code is invalid or expired.")
    reset_token = secrets.token_urlsafe(32)
    challenge.consumed_at = now
    challenge.reset_token_hash = hash_reset_token(reset_token)
    challenge.reset_expires_at = now + _dt.timedelta(seconds=RESET_GRANT_TTL_SECONDS)
    db.commit()
    return {"reset_token": reset_token, "expires_in": RESET_GRANT_TTL_SECONDS}


@router.post("/password-reset/complete")
def complete_password_reset(body: PasswordResetCompleteInput, db: Session = Depends(get_db)):
    challenge = db.get(AuthOTPChallenge, body.challenge_id)
    now = _dt.datetime.now(_dt.timezone.utc)
    if (challenge is None or challenge.purpose != "password_reset" or challenge.reset_token_hash is None
            or challenge.reset_expires_at is None or _aware(challenge.reset_expires_at) <= now
            or not hmac.compare_digest(challenge.reset_token_hash, hash_reset_token(body.reset_token))):
        raise HTTPException(status_code=400, detail="Password reset session is invalid or expired.")
    identity = db.get(UserIdentity, challenge.user_id)
    credential = db.get(UserCredential, challenge.user_id)
    if identity is None or credential is None or not identity.is_active:
        raise HTTPException(status_code=400, detail="Password reset session is invalid or expired.")
    credential.password_hash = _hash_password(body.new_password)
    challenge.reset_token_hash = None
    challenge.reset_expires_at = None
    identity.token_version += 1
    db.commit()
    return {"reset": True, "sessions_revoked": True, "message": "Password updated. Sign in with your new password."}
