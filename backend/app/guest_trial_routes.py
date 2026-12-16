"""Guest-trial session and isolated trial-data lifecycle."""
import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.guest_models import GuestTrial, GuestSession, GuestQuota, GuestTrialRecord
from app.security import consume_shared_rate_limit

router = APIRouter(prefix="/api/v1/guest-trials", tags=["Guest trials"])


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class GuestTrialRecordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    record_type: Literal["trial_note"] = "trial_note"
    payload: dict[str, Any] = Field(min_length=1)

    @field_validator("payload")
    @classmethod
    def validate_payload_size(cls, value: dict[str, Any]) -> dict[str, Any]:
        try:
            encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise ValueError("Payload must be JSON serializable") from exc
        if len(encoded) > 8192:
            raise ValueError("Guest trial record payload must not exceed 8192 bytes")
        return value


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
    # Return a stable, non-secret actor binding for Landing workers. The raw
    # bearer token is never copied into task payloads or persisted by this API.
    return {
        "guest_id": guest.id,
        "session_id": session.id,
        "session_expires_at": session.expires_at,
        "expires_at": guest.expires_at,
        "retention_until": guest.retention_until,
        "quota": quota,
    }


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


@router.post("/data", status_code=201)
def create_guest_trial_record(
    body: GuestTrialRecordInput,
    context=Depends(require_guest_access),
    db: Session = Depends(get_db),
):
    """Persist a bounded trial note under the authenticated guest identity only."""
    if not consume_guest_interaction(db, context["guest_id"], 1):
        db.rollback()
        raise HTTPException(status_code=429, detail="Guest trial interaction quota exhausted")
    record = GuestTrialRecord(
        id=str(uuid.uuid4()),
        guest_id=context["guest_id"],
        record_type=body.record_type,
        payload=body.payload,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _serialize_guest_record(record)


@router.get("/data")
def list_guest_trial_records(
    context=Depends(require_guest_access),
    db: Session = Depends(get_db),
):
    records = db.scalars(
        select(GuestTrialRecord)
        .where(GuestTrialRecord.guest_id == context["guest_id"])
        .order_by(GuestTrialRecord.created_at.asc())
    ).all()
    return {"items": [_serialize_guest_record(record) for record in records]}


@router.get("/data/{record_id}")
def get_guest_trial_record(
    record_id: str,
    context=Depends(require_guest_access),
    db: Session = Depends(get_db),
):
    record = db.scalar(select(GuestTrialRecord).where(
        GuestTrialRecord.id == record_id,
        GuestTrialRecord.guest_id == context["guest_id"],
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Guest trial record not found")
    return _serialize_guest_record(record)


@router.put("/data/{record_id}")
def update_guest_trial_record(
    record_id: str,
    body: GuestTrialRecordInput,
    context=Depends(require_guest_access),
    db: Session = Depends(get_db),
):
    record = db.scalar(select(GuestTrialRecord).where(
        GuestTrialRecord.id == record_id,
        GuestTrialRecord.guest_id == context["guest_id"],
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Guest trial record not found")
    if not consume_guest_interaction(db, context["guest_id"], 1):
        db.rollback()
        raise HTTPException(status_code=429, detail="Guest trial interaction quota exhausted")
    record.record_type = body.record_type
    record.payload = body.payload
    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)
    return _serialize_guest_record(record)


@router.delete("/data/{record_id}")
def delete_guest_trial_record(
    record_id: str,
    context=Depends(require_guest_access),
    db: Session = Depends(get_db),
):
    record = db.scalar(select(GuestTrialRecord).where(
        GuestTrialRecord.id == record_id,
        GuestTrialRecord.guest_id == context["guest_id"],
    ))
    if record is None:
        raise HTTPException(status_code=404, detail="Guest trial record not found")
    db.delete(record)
    db.commit()
    return {"deleted": True}


def _serialize_guest_record(record: GuestTrialRecord) -> dict:
    return {
        "id": record.id,
        "record_type": record.record_type,
        "payload": record.payload,
        "created_at": record.created_at.isoformat(),
        "updated_at": record.updated_at.isoformat(),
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


def is_guest_session_active(
    db: Session,
    *,
    guest_id: str,
    session_id: str,
    now: datetime | None = None,
) -> bool:
    """Revalidate a queued guest actor without retaining or replaying its bearer token.

    Workers must call this before processing and again before committing results.
    It checks both the specific session (including revocation/expiry) and the
    owning trial (active status, expiry and retention window).
    """
    if not isinstance(guest_id, str) or not guest_id:
        return False
    if not isinstance(session_id, str) or not session_id:
        return False
    current = now or datetime.now(timezone.utc)
    active_session = db.scalar(
        select(GuestSession.id)
        .join(GuestTrial, GuestTrial.id == GuestSession.guest_id)
        .where(
            GuestSession.id == session_id,
            GuestSession.guest_id == guest_id,
            GuestSession.revoked_at.is_(None),
            GuestSession.expires_at > current,
            GuestTrial.id == guest_id,
            GuestTrial.status == "active",
            GuestTrial.expires_at > current,
            GuestTrial.retention_until > current,
        )
        .limit(1)
    )
    return active_session is not None
