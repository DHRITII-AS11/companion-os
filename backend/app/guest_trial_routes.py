"""Guest-trial session lifecycle. Guest credentials are never principal tokens."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.guest_models import GuestTrial, GuestSession, GuestQuota
from app.security import consume_shared_rate_limit

router = APIRouter(prefix="/api/v1/guest-trials", tags=["Guest trials"])


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def require_guest_access(
    request: Request,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Resolve a dedicated Guest bearer credential; never populate principal_id."""
    if not authorization or not authorization.startswith("Guest "):
        raise HTTPException(status_code=401, detail="Guest session required")
    raw_token = authorization[6:].strip()
    if len(raw_token) < 40 or len(raw_token) > 256:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    now = datetime.now(timezone.utc)
    session = db.scalar(
        select(GuestSession).where(
            GuestSession.token_hash == _digest(raw_token),
            GuestSession.revoked_at.is_(None),
            GuestSession.expires_at > now,
        )
    )
    if session is None:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    guest = db.scalar(
        select(GuestTrial).where(
            GuestTrial.id == session.guest_id,
            GuestTrial.status == "active",
            GuestTrial.expires_at > now,
            GuestTrial.retention_until > now,
        )
    )
    if guest is None:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    quota = db.get(GuestQuota, guest.id)
    request.state.guest_id = guest.id
    # Deliberately do not set db.info["principal_id"] or request.state.principal_id.
    return {"guest_id": guest.id, "expires_at": guest.expires_at, "quota": quota}


@router.post("", status_code=201)
def start_guest_trial(request: Request, db: Session = Depends(get_db)):
    """Create an isolated anonymous trial; return the high-entropy session secret once."""
    client_ip = request.client.host if request.client else "unknown"
    if not consume_shared_rate_limit(
        f"guest-trial-start:{client_ip}",
        settings.guest_trial_start_limit,
        settings.guest_trial_start_window_seconds,
    ):
        raise HTTPException(status_code=429, detail="Guest trial creation rate limit exceeded")

    now = datetime.now(timezone.utc)
    expires = now + timedelta(seconds=settings.guest_trial_ttl_seconds)
    retention_until = expires + timedelta(days=settings.guest_trial_retention_days)
    guest_id = str(uuid.uuid4())
    raw_token = secrets.token_urlsafe(32)
    guest = GuestTrial(
        id=guest_id, status="active", policy_version="guest-v1",
        created_at=now, expires_at=expires, retention_until=retention_until,
    )
    session = GuestSession(
        id=str(uuid.uuid4()), guest_id=guest_id, token_hash=_digest(raw_token),
        created_at=now, expires_at=expires,
    )
    quota = GuestQuota(
        guest_id=guest_id, interactions_used=0,
        interaction_limit=settings.guest_trial_interaction_limit, updated_at=now,
    )
    # Flush the parent first: these tables have independent ORM mappers and
    # no relationship ordering, while both child rows enforce guest_id FKs.
    db.add(guest)
    db.flush()
    db.add_all([session, quota])
    db.commit()
    return {
        "guest_id": guest_id,
        "session_token": raw_token,
        "token_type": "Guest",
        "expires_at": expires.isoformat(),
        "quota": {"interactions_used": 0, "interaction_limit": quota.interaction_limit},
        "policy_version": guest.policy_version,
    }


@router.get("/me")
def guest_trial_me(context=Depends(require_guest_access)):
    quota = context["quota"]
    return {
        "guest_id": context["guest_id"],
        "expires_at": context["expires_at"].isoformat(),
        "quota": None if quota is None else {
            "interactions_used": quota.interactions_used,
            "interaction_limit": quota.interaction_limit,
            "remaining": max(0, quota.interaction_limit - quota.interactions_used),
        },
    }


@router.delete("/me")
def revoke_guest_trial(context=Depends(require_guest_access), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    guest = db.get(GuestTrial, context["guest_id"])
    if guest is None:
        raise HTTPException(status_code=404, detail="Guest trial not found")
    guest.status = "revoked"
    db.query(GuestSession).filter(
        GuestSession.guest_id == guest.id, GuestSession.revoked_at.is_(None)
    ).update({"revoked_at": now}, synchronize_session=False)
    db.commit()
    return {"revoked": True}


def purge_expired_guest_trials(db: Session, now: datetime | None = None) -> dict:
    """Remove expired session credentials and guest records after the retention window."""
    current = now or datetime.now(timezone.utc)
    expired_sessions = db.execute(
        delete(GuestSession).where(GuestSession.expires_at <= current)
    ).rowcount or 0
    expired_trials = db.execute(
        delete(GuestTrial).where(GuestTrial.retention_until <= current)
    ).rowcount or 0
    return {"sessions_deleted": int(expired_sessions), "trials_deleted": int(expired_trials)}


def consume_guest_interaction(db: Session, guest_id: str, units: int = 1) -> bool:
    """Atomically consume quota across workers; callers must use a transaction."""
    if type(units) is not int or units < 1 or units > 100:
        raise ValueError("Quota units must be an integer between 1 and 100")
    now = datetime.now(timezone.utc)
    changed = db.execute(
        update(GuestQuota)
        .where(
            GuestQuota.guest_id == guest_id,
            GuestQuota.guest_id.in_(
                select(GuestTrial.id).where(
                    GuestTrial.id == guest_id,
                    GuestTrial.status == "active",
                    GuestTrial.expires_at > now,
                    GuestTrial.retention_until > now,
                )
            ),
            GuestQuota.interactions_used + units <= GuestQuota.interaction_limit,
        )
        .values(interactions_used=GuestQuota.interactions_used + units, updated_at=now)
    ).rowcount
    return changed == 1
