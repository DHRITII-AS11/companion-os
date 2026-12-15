"""Strict registered-principal authentication for dual-proof operations.

Unlike the legacy local-development dependency, this dependency never accepts
implicit local identity or the administrative API_TOKEN as a principal proof.
"""
import hmac

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import UserIdentity
from app.security import verify_principal_token


def require_authenticated_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Require a valid canonical principal token; fail closed in every environment."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Principal bearer authentication required")
    credential = authorization[7:].strip()
    if not credential:
        raise HTTPException(status_code=401, detail="Principal bearer authentication required")

    # The master credential is never a registered-user session, even in dev/test.
    if settings.api_token and hmac.compare_digest(credential, settings.api_token):
        raise HTTPException(status_code=401, detail="A registered principal session is required")

    claims = verify_principal_token(credential)
    identity = db.scalar(
        select(UserIdentity).where(
            UserIdentity.id == claims["sub"],
            UserIdentity.is_active.is_(True),
        )
    )
    if identity is None:
        raise HTTPException(status_code=401, detail="Principal is inactive or unknown")
    if claims.get("ver", 0) != identity.token_version:
        raise HTTPException(status_code=401, detail="Session has been revoked. Authenticate again.")

    db.info["principal_id"] = identity.id
    request.state.principal_id = identity.id
    return {
        "user_id": identity.id,
        "handle": identity.handle,
        "display_name": identity.display_name,
        "legacy_local": identity.id == "local",
    }
