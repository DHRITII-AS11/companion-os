"""Guest-to-principal conversion with dual proof and transactional allowlisted transfer."""
import hashlib
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.guest_models import GuestSession, GuestTrial, GuestTrialConversion, GuestTrialRecord
from app.models import Resource
from app.principal_auth import require_authenticated_principal
from app.security import consume_shared_rate_limit

router = APIRouter(prefix="/api/v1/guest-trials/conversions", tags=["Guest trial conversion"])
CHALLENGE_TTL_SECONDS = 600


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    """Normalize SQLite's naive DateTime values and aware DB values to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def require_guest_conversion_access(
    request: Request,
    guest_authorization: str | None = Header(default=None, alias="X-Guest-Authorization"),
    db: Session = Depends(get_db),
):
    """Resolve guest proof from its own header while Authorization remains principal-only."""
    if not guest_authorization or not guest_authorization.startswith("Guest "):
        raise HTTPException(status_code=401, detail="Guest session proof required")
    raw_token = guest_authorization[6:].strip()
    if len(raw_token) < 40 or len(raw_token) > 256:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    now = _now()
    session = db.scalar(select(GuestSession).where(
        GuestSession.token_hash == _digest(raw_token),
        GuestSession.revoked_at.is_(None),
        GuestSession.expires_at > now,
    ))
    if session is None:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    guest = db.scalar(select(GuestTrial).where(
        GuestTrial.id == session.guest_id,
        GuestTrial.status == "active",
        GuestTrial.expires_at > now,
        GuestTrial.retention_until > now,
    ))
    if guest is None:
        raise HTTPException(status_code=401, detail="Invalid or expired guest session")
    request.state.guest_id = guest.id
    return {"guest_id": guest.id}


class ConversionStartInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    idempotency_key: str = Field(min_length=16, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$")


class ConversionConfirmInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    challenge: str = Field(min_length=32, max_length=128)


@router.post("", status_code=201)
def start_guest_conversion(
    body: ConversionStartInput,
    request: Request,
    guest=Depends(require_guest_conversion_access),
    principal=Depends(require_authenticated_principal),
    db: Session = Depends(get_db),
):
    """Issue a one-time challenge only after independently validating both identities."""
    guest_id = guest["guest_id"]
    principal_id = principal["user_id"]
    rate_key = f"guest-conversion-start:{guest_id}:{principal_id}"
    if not consume_shared_rate_limit(rate_key, 5, 3600):
        raise HTTPException(status_code=429, detail="Conversion challenge rate limit exceeded")
    raw_challenge = secrets.token_urlsafe(32)
    now = _now()
    row = GuestTrialConversion(
        id=str(uuid.uuid4()),
        guest_id=guest_id,
        principal_id=principal_id,
        challenge_hash=_digest(raw_challenge),
        idempotency_key=body.idempotency_key,
        status="pending",
        expires_at=now + timedelta(seconds=CHALLENGE_TTL_SECONDS),
        created_at=now,
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This idempotency key has already been used for a conversion",
        ) from exc
    return {
        "conversion_id": row.id,
        "challenge": raw_challenge,
        "expires_at": row.expires_at.isoformat(),
        "confirm_within_seconds": CHALLENGE_TTL_SECONDS,
    }


@router.post("/{conversion_id}/confirm")
def confirm_guest_conversion(
    conversion_id: str,
    body: ConversionConfirmInput,
    guest=Depends(require_guest_conversion_access),
    principal=Depends(require_authenticated_principal),
    db: Session = Depends(get_db),
):
    """Atomically move only allowlisted guest notes into the authenticated principal's scope."""
    guest_id = guest["guest_id"]
    principal_id = principal["user_id"]
    conversion = db.scalar(select(GuestTrialConversion).where(
        GuestTrialConversion.id == conversion_id,
        GuestTrialConversion.guest_id == guest_id,
        GuestTrialConversion.principal_id == principal_id,
    ))
    if conversion is None:
        raise HTTPException(status_code=404, detail="Conversion challenge not found")

    # Completed retries are safe and deterministic, but only under the same
    # independently authenticated guest + principal pair.
    if conversion.status == "completed":
        return {
            "converted": True,
            "conversion_id": conversion.id,
            "imported_count": conversion.imported_count,
            "resource_id": conversion.imported_resource_id,
            "idempotent_replay": True,
        }
    now = _now()
    if conversion.status != "pending" or _as_utc(conversion.expires_at) <= now:
        raise HTTPException(status_code=409, detail="Conversion challenge is expired or already consumed")
    if not hmac.compare_digest(conversion.challenge_hash, _digest(body.challenge)):
        raise HTTPException(status_code=400, detail="Invalid conversion challenge")

    # The principal dependency establishes the canonical owner context. Reuse
    # the existing workspace bootstrap rather than inventing a second workspace.
    from app.bootstrap import seed_personal_workspace
    seed_personal_workspace(db, principal_id)

    # Conditional claim is the concurrency boundary. A second worker cannot
    # claim the same pending challenge while the first transaction is active.
    claimed = db.execute(
        update(GuestTrialConversion)
        .where(
            GuestTrialConversion.id == conversion_id,
            GuestTrialConversion.guest_id == guest_id,
            GuestTrialConversion.principal_id == principal_id,
            GuestTrialConversion.status == "pending",
            GuestTrialConversion.expires_at > now,
            GuestTrialConversion.challenge_hash == _digest(body.challenge),
        )
        .values(status="processing")
        .execution_options(synchronize_session=False)
    )
    if claimed.rowcount != 1:
        db.rollback()
        current = db.scalar(select(GuestTrialConversion).where(GuestTrialConversion.id == conversion_id))
        if current is not None and current.status == "completed" and current.guest_id == guest_id and current.principal_id == principal_id:
            return {
                "converted": True,
                "conversion_id": current.id,
                "imported_count": current.imported_count,
                "resource_id": current.imported_resource_id,
                "idempotent_replay": True,
            }
        raise HTTPException(status_code=409, detail="Conversion challenge is expired or already consumed")

    records = db.scalars(
        select(GuestTrialRecord)
        .where(GuestTrialRecord.guest_id == guest_id, GuestTrialRecord.record_type == "trial_note")
        .order_by(GuestTrialRecord.created_at.asc())
    ).all()
    imported_resource_id = None
    if records:
        imported = Resource(
            owner_id=principal_id,
            resource_type="guest_trial_import",
            title="Imported guest trial notes",
            status="active",
            payload={
                "source": "guest_trial_conversion",
                "records": [
                    {
                        "record_type": record.record_type,
                        "payload": record.payload,
                        "created_at": record.created_at.isoformat(),
                    }
                    for record in records
                ],
                "converted_at": now.isoformat(),
            },
        )
        db.add(imported)
        db.flush()
        imported_resource_id = imported.id

    db.execute(delete(GuestTrialRecord).where(GuestTrialRecord.guest_id == guest_id))
    db.execute(update(GuestSession).where(
        GuestSession.guest_id == guest_id,
        GuestSession.revoked_at.is_(None),
    ).values(revoked_at=now))
    db.execute(update(GuestTrial).where(
        GuestTrial.id == guest_id,
        GuestTrial.status == "active",
    ).values(status="converted"))
    conversion.status = "completed"
    conversion.completed_at = now
    conversion.imported_count = len(records)
    conversion.imported_resource_id = imported_resource_id
    db.commit()
    return {
        "converted": True,
        "conversion_id": conversion.id,
        "imported_count": len(records),
        "resource_id": imported_resource_id,
        "idempotent_replay": False,
    }
