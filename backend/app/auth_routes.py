"""Canonical principal provisioning and public email/password authentication."""
import base64
import hashlib
import hmac
import logging
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth_models import EmailActionToken, PrincipalCredential
from app.config import settings
from app.db import get_db
from app.models import UserIdentity
from app.security import consume_shared_rate_limit, issue_principal_token, require_local_access

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
logger = logging.getLogger("companion.auth")
ACTION_TOKEN_TTL_MINUTES = 30
DUMMY_PASSWORD_HASH = "scrypt$16384$8$1$ABEiM0RVZneImaq7zN3u_w$RgZK2CmHnZnyYG80TZB2d_svUqLJLB-VJpPv25ln-i4"

def _now():
    return datetime.now(timezone.utc)

def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value

def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32, maxmem=128 * 1024 * 1024)
    return "scrypt$16384$8$1$" + base64.urlsafe_b64encode(salt).decode().rstrip("=") + "$" + base64.urlsafe_b64encode(digest).decode().rstrip("=")

def _verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, n, r, p, salt_text, digest_text = encoded.split("$")
        if algorithm != "scrypt" or (int(n), int(r), int(p)) != (16384, 8, 1):
            return False
        salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
        expected = base64.urlsafe_b64decode(digest_text + "=" * (-len(digest_text) % 4))
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32, maxmem=128 * 1024 * 1024)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

def _client_key(request: Request) -> str:
    # Forwarded headers are intentionally not trusted; deployments must configure trusted-proxy handling.
    return request.client.host if request.client else "unknown"

def _limit(request: Request, action: str, *, limit: int, window: int, subject: str = ""):
    ip_hash = hashlib.sha256(_client_key(request).encode()).hexdigest()
    subject_hash = hashlib.sha256(subject.casefold().encode()).hexdigest() if subject else "none"
    if not consume_shared_rate_limit(f"public-auth:{action}:{ip_hash}:{subject_hash}", limit, window):
        raise HTTPException(status_code=429, detail="Too many authentication attempts. Try again later.")

def _email_ready() -> bool:
    if settings.environment.lower() in {"development", "test"}:
        return True
    return bool(settings.smtp_host and settings.smtp_from_email)

def _send_action_email(email: str, purpose: str, raw_token: str):
    if settings.environment.lower() in {"development", "test"}:
        return
    if not _email_ready():
        raise RuntimeError("SMTP delivery is not configured")
    label = "verify your email address" if purpose == "verify_email" else "reset your password"
    message = EmailMessage()
    message["Subject"] = "Companion OS account security"
    message["From"] = settings.smtp_from_email
    message["To"] = email
    message.set_content(f"Use this one-time Companion OS code to {label}:\n\n{raw_token}\n\nThis code expires in {ACTION_TOKEN_TTL_MINUTES} minutes. If you did not request it, ignore this email.")
    context = ssl.create_default_context()
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10, context=context) as server:
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(message)

def _new_action_token(db: Session, user_id: str, purpose: str) -> str:
    now = _now()
    db.execute(update(EmailActionToken).where(
        EmailActionToken.user_id == user_id,
        EmailActionToken.purpose == purpose,
        EmailActionToken.consumed_at.is_(None),
    ).values(consumed_at=now))
    raw = secrets.token_urlsafe(32)
    db.add(EmailActionToken(
        id=secrets.token_urlsafe(18), user_id=user_id, purpose=purpose,
        token_hash=hashlib.sha256(raw.encode()).hexdigest(),
        expires_at=now + timedelta(minutes=ACTION_TOKEN_TTL_MINUTES),
    ))
    return raw

def _action_token(db: Session, raw: str, purpose: str) -> EmailActionToken:
    """Atomically claim an unexpired one-time token inside the caller's transaction."""
    if not raw or len(raw) > 128:
        raise HTTPException(status_code=400, detail="Invalid or expired action code")
    digest = hashlib.sha256(raw.encode()).hexdigest()
    row = db.scalar(select(EmailActionToken).where(
        EmailActionToken.token_hash == digest,
        EmailActionToken.purpose == purpose,
        EmailActionToken.consumed_at.is_(None),
    ))
    now = _now()
    if row is None or _aware(row.expires_at) <= now:
        raise HTTPException(status_code=400, detail="Invalid or expired action code")
    # A read-then-write check alone permits two concurrent requests to redeem
    # the same token. The conditional UPDATE is the single-winner claim.
    claimed = db.execute(
        update(EmailActionToken)
        .where(
            EmailActionToken.id == row.id,
            EmailActionToken.consumed_at.is_(None),
            EmailActionToken.expires_at > now,
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    if claimed.rowcount != 1:
        raise HTTPException(status_code=400, detail="Invalid or expired action code")
    row.consumed_at = now
    return row

def _finish_workspace_bootstrap(db: Session, user_id: str):
    db.info["principal_id"] = user_id
    try:
        from app.academy import seed_academy
        from app.bootstrap import seed_personal_workspace
        seed_academy(db)
        seed_personal_workspace(db, user_id)
    finally:
        db.info.pop("principal_id", None)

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

class PublicRegistrationInput(PrincipalProvisionInput):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            raise ValueError("Enter a valid email address")
        return normalized

class PublicLoginInput(BaseModel):
    identifier: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

class EmailActionInput(BaseModel):
    token: str = Field(min_length=20, max_length=128)

class RecoveryRequestInput(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().casefold()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", normalized):
            raise ValueError("Enter a valid email address")
        return normalized

class PasswordResetInput(EmailActionInput):
    new_password: str = Field(min_length=12, max_length=128)

@router.post("/register", status_code=202)
def public_register(body: PublicRegistrationInput, request: Request, db: Session = Depends(get_db)):
    """Create an unverified canonical UserIdentity; no master provisioning secret is accepted."""
    _limit(request, "register-ip", limit=5, window=3600)
    _limit(request, "register-email", limit=3, window=3600, subject=body.email)
    if not _email_ready():
        raise HTTPException(status_code=503, detail="Account email delivery is not configured")
    handle = body.handle.casefold()
    if handle == "local":
        raise HTTPException(status_code=409, detail="This username is reserved")
    if db.scalar(select(UserIdentity).where(UserIdentity.handle == handle)) or db.scalar(select(PrincipalCredential).where(PrincipalCredential.email == body.email)):
        raise HTTPException(status_code=409, detail="Username or email is already registered")
    identity = UserIdentity(id=secrets.token_urlsafe(24), handle=handle, display_name=body.display_name.strip(), is_active=True)
    credential = PrincipalCredential(user_id=identity.id, email=body.email, password_hash=_hash_password(body.password))
    try:
        # Persist the canonical parent first. This makes the FK ordering explicit
        # across SQLite/PostgreSQL even though the credential/action models do
        # not introduce a second principal registry or ORM relationship graph.
        db.add(identity)
        db.flush()
        db.add(credential)
        raw = _new_action_token(db, identity.id, "verify_email")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username or email is already registered") from exc
    try:
        _send_action_email(body.email, "verify_email", raw)
    except Exception as exc:
        logger.warning("Verification email delivery failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Account created; verification email delivery failed. Request a new code.")
    result = {"message": "If registration details are valid, a verification code has been issued."}
    if settings.environment.lower() in {"development", "test"}:
        result["verification_token"] = raw
    return result

@router.post("/verification/resend", status_code=202)
def resend_verification(body: RecoveryRequestInput, request: Request, db: Session = Depends(get_db)):
    _limit(request, "verify-resend-ip", limit=5, window=3600)
    _limit(request, "verify-resend-email", limit=3, window=3600, subject=body.email)
    credential = db.scalar(select(PrincipalCredential).where(PrincipalCredential.email == body.email))
    if credential is not None and credential.email_verified_at is None and _email_ready():
        raw = _new_action_token(db, credential.user_id, "verify_email")
        db.commit()
        try:
            _send_action_email(body.email, "verify_email", raw)
        except Exception as exc:
            logger.warning("Verification resend delivery failed: %s", type(exc).__name__)
        if settings.environment.lower() in {"development", "test"}:
            return {"message": "If the account exists, a verification code has been issued.", "verification_token": raw}
    return {"message": "If the account exists and needs verification, a code has been issued."}

@router.post("/verify-email")
def verify_email(body: EmailActionInput, db: Session = Depends(get_db)):
    action = _action_token(db, body.token, "verify_email")
    credential = db.get(PrincipalCredential, action.user_id)
    identity = db.get(UserIdentity, action.user_id)
    if credential is None or identity is None or not identity.is_active:
        raise HTTPException(status_code=400, detail="Invalid or expired action code")
    now = _now()
    action.consumed_at = now
    credential.email_verified_at = now
    db.commit()
    _finish_workspace_bootstrap(db, identity.id)
    return {"verified": True, "message": "Email address verified. You can now sign in."}

@router.post("/login")
def public_login(body: PublicLoginInput, request: Request, db: Session = Depends(get_db)):
    identifier = body.identifier.strip().casefold()
    _limit(request, "login-ip", limit=20, window=900)
    _limit(request, "login-identifier", limit=8, window=900, subject=identifier)
    credential = db.scalar(select(PrincipalCredential).where(PrincipalCredential.email == identifier))
    if credential is None:
        identity_by_handle = db.scalar(select(UserIdentity).where(UserIdentity.handle == identifier))
        credential = db.get(PrincipalCredential, identity_by_handle.id) if identity_by_handle is not None else None
    password_ok = _verify_password(body.password, credential.password_hash if credential is not None else DUMMY_PASSWORD_HASH)
    if credential is None or not password_ok:
        raise HTTPException(status_code=401, detail="Invalid username/email or password")
    identity = db.get(UserIdentity, credential.user_id)
    if identity is None or not identity.is_active:
        raise HTTPException(status_code=401, detail="Invalid username/email or password")
    if credential.email_verified_at is None:
        raise HTTPException(status_code=403, detail="Verify your email address before signing in")
    if len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Principal authentication is not configured")
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "handle": identity.handle, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}

@router.post("/password-recovery/request", status_code=202)
def request_password_recovery(body: RecoveryRequestInput, request: Request, db: Session = Depends(get_db)):
    _limit(request, "recovery-ip", limit=5, window=3600)
    _limit(request, "recovery-email", limit=3, window=3600, subject=body.email)
    credential = db.scalar(select(PrincipalCredential).where(PrincipalCredential.email == body.email))
    if credential is not None and credential.email_verified_at is not None and _email_ready():
        raw = _new_action_token(db, credential.user_id, "password_reset")
        db.commit()
        try:
            _send_action_email(body.email, "password_reset", raw)
        except Exception as exc:
            logger.warning("Password recovery email delivery failed: %s", type(exc).__name__)
        if settings.environment.lower() in {"development", "test"}:
            return {"message": "If the account exists, a recovery code has been issued.", "reset_token": raw}
    return {"message": "If the account exists, a recovery code has been issued."}

@router.post("/password-recovery/confirm")
def confirm_password_recovery(body: PasswordResetInput, db: Session = Depends(get_db)):
    action = _action_token(db, body.token, "password_reset")
    credential = db.get(PrincipalCredential, action.user_id)
    identity = db.get(UserIdentity, action.user_id)
    if credential is None or identity is None or not identity.is_active or credential.email_verified_at is None:
        raise HTTPException(status_code=400, detail="Invalid or expired action code")
    now = _now()
    credential.password_hash = _hash_password(body.new_password)
    credential.updated_at = now
    identity.token_version += 1
    action.consumed_at = now
    db.execute(update(EmailActionToken).where(
        EmailActionToken.user_id == identity.id,
        EmailActionToken.purpose == "password_reset",
        EmailActionToken.consumed_at.is_(None),
    ).values(consumed_at=now))
    db.commit()
    return {"password_reset": True, "sessions_revoked": True}

@router.post("/principals", status_code=201)
def provision_principal(body: PrincipalProvisionInput, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    """Administrative principal provisioning; deliberately not public signup."""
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
    _finish_workspace_bootstrap(db, identity.id)
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "handle": identity.handle, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}

@router.get("/me")
def current_principal(principal=Depends(require_local_access)):
    return {"user_id": principal["user_id"], "handle": principal["handle"],
            "display_name": principal["display_name"], "legacy_local": principal["legacy_local"]}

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
def rotate_principal_token(body: PrincipalTokenRotateInput, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not settings.api_token or not authorization or not hmac.compare_digest(authorization, f"Bearer {settings.api_token}"):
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
