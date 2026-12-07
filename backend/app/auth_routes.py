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
from app.auth_models import UserCredential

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
