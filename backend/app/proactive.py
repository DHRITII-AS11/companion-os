"""Persistent, tenant-scoped proactive notifications and scheduled in-app reminders."""
from datetime import datetime, timedelta, timezone
import hashlib
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Notification, Resource
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/proactive", tags=["Proactive Intelligence"])


def now():
    return datetime.now(timezone.utc)


class NotificationSchedule(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    message: str = Field(min_length=1, max_length=1000)
    category: Literal["reminder", "goal", "learning", "system"] = "reminder"
    scheduled_at: datetime
    idempotency_key: str = Field(min_length=8, max_length=120)

    @field_validator("scheduled_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("scheduled_at must include a timezone")
        return value


def view(row: Notification):
    return {"id": row.id, "title": row.title, "message": row.message, "category": row.category,
            "status": row.status, "scheduled_at": row.scheduled_at.isoformat(),
            "delivered_at": row.delivered_at.isoformat() if row.delivered_at else None,
            "read_at": row.read_at.isoformat() if row.read_at else None,
            "attempts": row.attempts, "created_at": row.created_at.isoformat()}


@router.get("/notifications")
def list_notifications(unread_only: bool = False, limit: int = Query(default=100, ge=1, le=250),
                       db: Session = Depends(get_db), principal=Depends(require_local_access)):
    stmt = select(Notification).order_by(Notification.scheduled_at.desc()).limit(limit)
    if unread_only:
        stmt = stmt.where(Notification.status == "delivered", Notification.read_at.is_(None))
    return [view(row) for row in db.scalars(stmt).all()]


@router.post("/notifications", status_code=201)
def schedule_notification(body: NotificationSchedule, db: Session = Depends(get_db),
                          principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    # Idempotency keys are scoped to the authenticated owner. A globally unique
    # client key must never let one principal collide with or probe another's row.
    owner_namespace = hashlib.sha256(owner_id.encode("utf-8")).hexdigest()[:24]
    event_key = f"api:{owner_namespace}:{body.idempotency_key}"
    row = db.scalar(select(Notification).where(Notification.event_key == event_key))
    if row:
        return {**view(row), "idempotent": True}
    row = Notification(owner_id=owner_id, event_key=event_key, category=body.category,
                       title=body.title.strip(), message=body.message.strip(), status="scheduled",
                       scheduled_at=body.scheduled_at.astimezone(timezone.utc), attempts=0)
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        row = db.scalar(select(Notification).where(Notification.event_key == event_key))
        if row:
            return {**view(row), "idempotent": True}
        raise
    db.refresh(row)
    return {**view(row), "idempotent": False}


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: int, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = db.get(Notification, notification_id)
    if not row:
        raise HTTPException(404, "Notification not found.")
    if row.status == "scheduled":
        raise HTTPException(409, "A scheduled notification cannot be marked read before delivery.")
    if row.read_at is None:
        row.read_at = now()
        row.status = "read"
        db.commit()
    return view(row)


@router.post("/notifications/{notification_id}/snooze")
def snooze(notification_id: int, minutes: int = Query(default=15, ge=5, le=1440),
           db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = db.get(Notification, notification_id)
    if not row:
        raise HTTPException(404, "Notification not found.")
    if row.status not in {"delivered", "read"}:
        raise HTTPException(409, "Only delivered notifications can be snoozed.")
    row.status = "scheduled"
    row.scheduled_at = now() + timedelta(minutes=minutes)
    row.delivered_at = None
    row.read_at = None
    db.commit()
    return view(row)


@router.get("/summary")
def notification_summary(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    rows = db.scalars(select(Notification)).all()
    unread = sum(1 for row in rows if row.status == "delivered" and row.read_at is None)
    scheduled = sum(1 for row in rows if row.status == "scheduled")
    return {"unread": unread, "scheduled": scheduled, "total": len(rows)}


def _claim_scheduled_notification(db: Session, notification_id: int, owner_id: str, current: datetime) -> bool:
    """Atomically claim one due notification so concurrent schedulers cannot deliver it twice.

    The status predicate is the compare-and-swap guard. A worker that selected a
    stale due row loses the claim once another worker has changed it from
    scheduled to delivered.
    """
    result = db.execute(
        update(Notification)
        .where(
            Notification.id == notification_id,
            Notification.owner_id == owner_id,
            Notification.status == "scheduled",
            Notification.scheduled_at <= current,
        )
        .values(
            status="delivered",
            delivered_at=current,
            attempts=Notification.attempts + 1,
            last_error=None,
        )
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def process_due_notifications(db: Session, owner_id: str, now_at: datetime | None = None) -> dict:
    """Materialize due reminders and deliver scheduled in-app notifications idempotently."""
    current = (now_at or now()).astimezone(timezone.utc)
    if db.info.get("principal_id") != owner_id:
        raise PermissionError("Notification processing requires the matching principal context")
    created = 0
    delivered = 0
    reminders = db.scalars(select(Resource).where(
        Resource.resource_type == "reminder", Resource.status == "active")).all()
    for reminder in reminders:
        if reminder.payload.get("notified") or not reminder.payload.get("due_at"):
            continue
        try:
            due_at = datetime.fromisoformat(str(reminder.payload["due_at"]).replace("Z", "+00:00"))
            if due_at.tzinfo is None:
                due_at = due_at.replace(tzinfo=timezone.utc)
            due_at = due_at.astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        if due_at > current:
            continue
        event_key = "reminder:" + str(reminder.id) + ":" + due_at.isoformat()
        existing = db.scalar(select(Notification).where(Notification.event_key == event_key))
        if not existing:
            try:
                with db.begin_nested():
                    db.add(Notification(owner_id=owner_id, event_key=event_key, category="reminder",
                        title=reminder.title[:180], message=str(reminder.payload.get("message", reminder.title))[:1000],
                        status="delivered", scheduled_at=due_at, delivered_at=current, attempts=1))
                    db.flush()
                created += 1
            except IntegrityError:
                pass
        reminder.payload = {**reminder.payload, "notified": True, "notified_at": current.isoformat()}
    # Deadline awareness creates one in-app nudge 24 hours before an unfinished goal.
    goals = db.scalars(select(Resource).where(Resource.resource_type == "goal")).all()
    for goal in goals:
        if goal.status in {"completed", "done", "archived"}:
            continue
        raw_deadline = (goal.payload or {}).get("deadline") or (goal.payload or {}).get("target_date") or (goal.payload or {}).get("due_date")
        if not raw_deadline:
            continue
        try:
            deadline = datetime.fromisoformat(str(raw_deadline).replace("Z", "+00:00"))
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=timezone.utc)
            notify_at = deadline.astimezone(timezone.utc) - timedelta(hours=24)
        except (TypeError, ValueError):
            continue
        event_key = "goal-deadline:" + str(goal.id) + ":" + deadline.isoformat()
        existing = db.scalar(select(Notification).where(Notification.event_key == event_key))
        if not existing:
            try:
                with db.begin_nested():
                    db.add(Notification(owner_id=owner_id, event_key=event_key, category="goal",
                        title="Goal deadline approaching", message="Review your next step for: " + goal.title[:150],
                        status="scheduled", scheduled_at=notify_at, attempts=0))
                    db.flush()
            except IntegrityError:
                pass
    # Select candidate IDs, then claim each with a conditional UPDATE. Two
    # scheduler processes may observe the same due ID, but only one can change
    # its state from scheduled to delivered and increment its attempt counter.
    due_ids = db.scalars(select(Notification.id).where(
        Notification.owner_id == owner_id,
        Notification.status == "scheduled",
        Notification.scheduled_at <= current,
    )).all()
    for notification_id in due_ids:
        if _claim_scheduled_notification(db, notification_id, owner_id, current):
            delivered += 1
    return {"reminders_materialized": created, "scheduled_delivered": delivered}
