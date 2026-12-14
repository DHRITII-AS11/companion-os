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
        # Provision identity and all learner-owned starter records atomically.
        # Seed helpers are explicitly told not to commit their own transactions.
        db.flush()
        db.info["principal_id"] = identity.id
        from app.academy import seed_academy
        seed_academy(db, commit=False)
        from app.bootstrap import seed_personal_workspace
        seed_personal_workspace(db, identity.id, commit=False)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Handle already exists") from exc
    except Exception:
        db.rollback()
        raise
    finally:
        db.info.pop("principal_id", None)
    token = issue_principal_token(identity.id, token_version=identity.token_version)
    return {"user_id": identity.id, "handle": identity.handle, "display_name": identity.display_name,
            "access_token": token, "token_type": "bearer", "expires_in": settings.principal_token_ttl_seconds}



class PrincipalStatusInput(BaseModel):
    is_active: bool


def _require_master_credential(authorization: str | None) -> None:
    if not settings.api_token or len(settings.api_token) < 32:
        raise HTTPException(status_code=503, detail="Secure master API_TOKEN is not configured")
    if len(settings.principal_token_secret) < 32 or hmac.compare_digest(settings.api_token, settings.principal_token_secret):
        raise HTTPException(status_code=503, detail="Master and principal-token secrets must be strong and distinct")
    if not authorization or not authorization.startswith("Bearer ") or not hmac.compare_digest(
        authorization[7:], settings.api_token
    ):
        raise HTTPException(status_code=403, detail="Master provisioning credential required")


@router.get("/principals")
def list_principals(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    """List non-secret account metadata for the trusted platform operator."""
    _require_master_credential(authorization)
    rows = db.scalars(select(UserIdentity).order_by(UserIdentity.created_at.asc())).all()
    return [{"user_id": row.id, "handle": row.handle, "display_name": row.display_name,
             "is_active": row.is_active, "token_version": row.token_version,
             "created_at": row.created_at.isoformat()} for row in rows]


@router.patch("/principals/{handle}/status")
def set_principal_status(handle: str, body: PrincipalStatusInput,
                         authorization: str | None = Header(default=None),
                         db: Session = Depends(get_db)):
    """Activate/deactivate a principal and revoke all previously issued sessions."""
    _require_master_credential(authorization)
    normalized = handle.casefold()
    if normalized == "local":
        raise HTTPException(status_code=409, detail="The reserved legacy local identity cannot be disabled here")
    identity = db.scalar(select(UserIdentity).where(UserIdentity.handle == normalized))
    if identity is None:
        raise HTTPException(status_code=404, detail="Principal not found")
    sessions_revoked = identity.is_active != body.is_active
    if sessions_revoked:
        identity.is_active = body.is_active
        identity.token_version += 1
        db.commit()
        db.refresh(identity)
    return {"user_id": identity.id, "handle": identity.handle, "is_active": identity.is_active,
            "token_version": identity.token_version, "sessions_revoked": sessions_revoked}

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
