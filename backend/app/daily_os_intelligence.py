"""Behaviour-aware Daily OS intelligence APIs.

The first vertical slice establishes privacy-conscious activity evidence, learner-state
aggregation and explainable next-best-action recommendations. It deliberately avoids
claiming mastery from clicks or time-on-platform.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ActivityEvent, ActivityConsent, ActivityConsentHistory, Resource
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/daily-os", tags=["Daily OS Intelligence"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat()


def _consent(db: Session, owner_id: str = "local") -> ActivityConsent | None:
    return db.scalar(select(ActivityConsent).where(ActivityConsent.owner_id == owner_id))


def activity_collection_enabled(db: Session, owner_id: str = "local") -> bool:
    consent = _consent(db, owner_id)
    return bool(consent and consent.analytics_enabled)


def purge_expired_activity_events(db: Session, *, now: datetime | None = None) -> dict:
    """Apply each principal's retention policy without crossing ownership boundaries."""
    deleted_normalized = deleted_legacy = 0
    consents = db.scalars(select(ActivityConsent)).all()
    for consent in consents:
        cutoff = (now or utc_now()) - timedelta(days=consent.retention_days)
        result = db.execute(delete(ActivityEvent).where(
            ActivityEvent.owner_id == consent.owner_id, ActivityEvent.occurred_at < cutoff
        ))
        deleted_normalized += max(0, result.rowcount or 0)
        legacy = db.scalars(select(Resource).where(
            Resource.resource_type == "activity_event", Resource.owner_id == consent.owner_id
        )).all()
        for row in legacy:
            try:
                stamp = datetime.fromisoformat(str((row.payload or {}).get("occurred_at", "")).replace("Z", "+00:00"))
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=timezone.utc)
                expired = stamp < cutoff
            except (TypeError, ValueError):
                expired = True
            if expired:
                db.delete(row)
                deleted_legacy += 1
    db.commit()
    return {"deleted_normalized": deleted_normalized, "deleted_legacy": deleted_legacy}


def emit_activity_event(
    db: Session,
    *,
    source: str,
    activity_type: str,
    action: str,
    outcome: str,
    skill_tags: list[str] | None = None,
    duration_seconds: int | None = None,
    score: float | None = None,
    difficulty: str = "unknown",
    evidence_ref: str | None = None,
    occurred_at: datetime | None = None,
    idempotency_key: str | None = None,
    owner_id: str = "local",
) -> ActivityEvent | None:
    """Persist a compact, privacy-minimized platform signal in the caller's transaction.

    Callers must pass only learning-relevant metadata. Never pass source code,
    chat transcripts, lesson bodies, credentials, or other user-generated content.
    The caller owns commit/rollback so the evidence event is atomic with its action.
    """
    if not activity_collection_enabled(db, owner_id):
        return None
    # Reject malformed internal signals instead of silently coercing evidence.
    if not source or len(source) > 48 or not activity_type or len(activity_type) > 48:
        raise ValueError("Activity source and type must be non-empty and within 48 characters")
    if not action or len(action) > 100 or not outcome or len(outcome) > 32:
        raise ValueError("Activity action and outcome must be non-empty and within their schema limits")
    if duration_seconds is not None and (isinstance(duration_seconds, bool) or int(duration_seconds) < 0 or int(duration_seconds) > 86400):
        raise ValueError("Activity duration_seconds must be between 0 and 86400")
    if score is not None and not 0 <= float(score) <= 100:
        raise ValueError("Activity score must be between 0 and 100")
    # Platform modules use several equivalent labels (easy/medium/hard, etc.).
    # Normalize them into the evidence schema rather than failing a source workflow.
    difficulty_aliases = {
        "introductory": "introductory", "intro": "introductory",
        "beginner": "beginner", "easy": "beginner",
        "intermediate": "intermediate", "medium": "intermediate",
        "advanced": "advanced", "hard": "advanced",
        "unknown": "unknown", "mixed": "unknown",
    }
    difficulty = difficulty_aliases.get(str(difficulty).strip().casefold(), "unknown")
    stamp = occurred_at or utc_now()
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("Activity timestamps must be timezone-aware")
    normalized_tags = list(dict.fromkeys((tag or "").strip().casefold() for tag in (skill_tags or []) if (tag or "").strip()))
    if len(normalized_tags) > 20 or any(len(tag) > 64 for tag in normalized_tags):
        raise ValueError("Activity skill tags exceed schema limits")
    row = ActivityEvent(
        owner_id=owner_id,
        source=source[:48],
        activity_type=activity_type[:48],
        action=action[:100],
        outcome=outcome[:32],
        skill_tags=normalized_tags,
        duration_seconds=int(duration_seconds) if duration_seconds is not None else None,
        score=float(score) if score is not None else None,
        difficulty=difficulty[:24],
        evidence_ref=evidence_ref[:160] if evidence_ref else None,
        idempotency_key=idempotency_key[:160] if idempotency_key else None,
        occurred_at=stamp,
        recorded_at=utc_now(),
        schema_version=1,
    )
    db.add(row)
    db.flush()
    return row


def _event_view(row: ActivityEvent) -> dict:
    return {
        "id": row.id,
        "source": row.source,
        "activity_type": row.activity_type,
        "action": row.action,
        "outcome": row.outcome,
        "skill_tags": row.skill_tags or [],
        "duration_seconds": row.duration_seconds,
        "score": row.score,
        "difficulty": row.difficulty,
        "evidence_ref": row.evidence_ref,
        "occurred_at": row.occurred_at.isoformat() if row.occurred_at else None,
        "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
        "schema_version": row.schema_version,
    }


def _activity_events(db: Session, cutoff: datetime, limit: int = 5000, owner_id: str = "local") -> list[dict]:
    """Return the newest events across normalized and legacy stores without starving either.

    Legacy timestamps live in JSON, so they cannot be portably filtered or ordered in
    SQL across the supported SQLite/PostgreSQL dialects. Read the transitional legacy
    set, normalize timestamps, then perform one stable merge before applying the limit.
    """
    if not activity_collection_enabled(db, owner_id):
        return []
    bounded_limit = max(1, min(int(limit), 5000))
    rows = db.scalars(
        select(ActivityEvent)
        .where(ActivityEvent.owner_id == owner_id, ActivityEvent.occurred_at >= cutoff)
        .order_by(ActivityEvent.occurred_at.desc(), ActivityEvent.id.desc())
        .limit(bounded_limit)
    ).all()
    events = [_event_view(row) for row in rows]
    legacy = db.scalars(
        select(Resource).where(Resource.resource_type == "activity_event", Resource.owner_id == owner_id)
    ).all()
    for row in legacy:
        payload = row.payload or {}
        try:
            stamp = datetime.fromisoformat(str(payload.get("occurred_at", "")).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            continue
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        if stamp >= cutoff:
            events.append({**payload, "id": f"legacy-{row.id}", "occurred_at": stamp.isoformat()})
    events.sort(
        key=lambda item: (str(item.get("occurred_at", "")), str(item.get("id", ""))),
        reverse=True,
    )
    return events[:bounded_limit]



def _resource(db: Session, kind: str, item_id: int, owner_id: str = "local") -> Resource:
    row = db.scalar(select(Resource).where(Resource.id == item_id, Resource.resource_type == kind, Resource.owner_id == owner_id))
    if row is None:
        raise HTTPException(404, f"{kind.replace('_', ' ').title()} not found")
    return row


def _view(row: Resource) -> dict:
    return {
        "id": row.id,
        "title": row.title,
        "status": row.status,
        **(row.payload or {}),
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


class ActivityConsentInput(BaseModel):
    analytics_enabled: bool
    retention_days: int = Field(default=365, ge=30, le=3650)
    policy_version: str = Field(default="1", min_length=1, max_length=32)


@router.get("/consent")
def get_activity_consent(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    row = _consent(db, owner_id)
    return {
        "analytics_enabled": bool(row and row.analytics_enabled),
        "retention_days": row.retention_days if row else 365,
        "policy_version": row.policy_version if row else "1",
        "explicit_consent_required": True,
    }


@router.put("/consent")
def set_activity_consent(body: ActivityConsentInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    row = _consent(db, owner_id)
    if row is None:
        row = ActivityConsent(owner_id=owner_id, analytics_enabled=body.analytics_enabled,
                              retention_days=body.retention_days, policy_version=body.policy_version)
        db.add(row)
    else:
        row.analytics_enabled = body.analytics_enabled
        row.retention_days = body.retention_days
        row.policy_version = body.policy_version
        row.updated_at = utc_now()
    db.add(ActivityConsentHistory(
        owner_id=owner_id,
        analytics_enabled=body.analytics_enabled,
        retention_days=body.retention_days,
        policy_version=body.policy_version,
        changed_at=utc_now(),
    ))
    db.commit()
    return {
        "analytics_enabled": bool(row.analytics_enabled),
        "retention_days": row.retention_days,
        "policy_version": row.policy_version,
        "explicit_consent_required": True,
    }


@router.delete("/activity")
def delete_activity_data(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Permanently remove only this principal's behavioural evidence and derivatives."""
    owner_id = principal["user_id"]
    normalized = db.scalars(select(ActivityEvent).where(ActivityEvent.owner_id == owner_id)).all()
    legacy = db.scalars(select(Resource).where(Resource.resource_type == "activity_event", Resource.owner_id == owner_id)).all()
    recommendations = db.scalars(select(Resource).where(Resource.resource_type == "daily_recommendation", Resource.owner_id == owner_id)).all()
    for row in [*normalized, *legacy, *recommendations]:
        db.delete(row)
    consent = _consent(db, owner_id)
    if consent is not None:
        consent.analytics_enabled = False
        consent.updated_at = utc_now()
        db.add(ActivityConsentHistory(
            owner_id=owner_id,
            analytics_enabled=False, retention_days=consent.retention_days,
            policy_version=consent.policy_version, changed_at=utc_now(),
        ))
    db.commit()
    return {
        "deleted": True,
        "normalized_events_deleted": len(normalized),
        "legacy_events_deleted": len(legacy),
        "derived_recommendations_deleted": len(recommendations),
        "collection_enabled": False,
    }


class LearnerProfileInput(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    experience_level: Literal["beginner", "intermediate", "advanced", "exploring"] = "beginner"
    interests: list[str] = Field(default_factory=list, max_length=30)
    preferred_learning_modes: list[Literal["reading", "video", "guided", "practice", "project", "challenge", "discussion"]] = Field(default_factory=list, max_length=7)
    available_minutes_per_day: int = Field(default=90, ge=15, le=960)
    available_days: list[int] = Field(default_factory=lambda: [0, 1, 2, 3, 4, 5, 6], max_length=7)
    constraints: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("interests", "constraints")
    @classmethod
    def clean_strings(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(v.strip()[:80] for v in values if v.strip()))
        return cleaned


class GoalInput(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=1200)
    target_date: datetime | None = None
    priority: Literal["low", "normal", "high", "critical"] = "normal"
    skill_tags: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("skill_tags")
    @classmethod
    def clean_tags(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(v.strip().casefold()[:64] for v in values if v.strip()))


class ActivityEventInput(BaseModel):
    source: Literal["academy", "quiz", "code_practice", "engineering_arena", "project_forge", "creative_zone", "knowledge_library", "companion", "daily_os", "external"]
    activity_type: Literal["lesson", "course", "quiz", "coding_problem", "challenge", "project", "creative_work", "reading", "revision", "conversation", "planning", "focus_session", "other"]
    action: str = Field(min_length=2, max_length=100)
    outcome: Literal["started", "completed", "passed", "failed", "abandoned", "reviewed", "submitted"] = "completed"
    skill_tags: list[str] = Field(default_factory=list, max_length=20)
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)
    score: float | None = Field(default=None, ge=0, le=100)
    difficulty: Literal["introductory", "beginner", "intermediate", "advanced", "unknown"] = "unknown"
    evidence_ref: str | None = Field(default=None, max_length=160)
    occurred_at: datetime | None = None

    @field_validator("skill_tags")
    @classmethod
    def normalize_tags(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(v.strip().casefold()[:64] for v in values if v.strip()))

    @field_validator("occurred_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("occurred_at must include a timezone")
        return value


class RecommendationFeedback(BaseModel):
    feedback: Literal["helpful", "not_relevant", "too_easy", "too_hard", "already_done", "snooze"]
    note: str = Field(default="", max_length=500)


def _profile(db: Session, owner_id: str = "local") -> Resource | None:
    return db.scalar(select(Resource).where(Resource.resource_type == "learner_profile", Resource.owner_id == owner_id).order_by(Resource.id.asc()))


@router.get("/profile")
def get_profile(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _profile(db, principal["user_id"])
    return _view(row) if row else {"configured": False, "experience_level": "beginner", "available_minutes_per_day": 90}


@router.put("/profile")
def save_profile(body: LearnerProfileInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    row = _profile(db, owner_id)
    payload = {**body.model_dump(), "configured": True, "updated_at": iso_now()}
    if row:
        row.title = body.display_name or "Learner profile"
        row.payload = payload
    else:
        row = Resource(owner_id=owner_id, resource_type="learner_profile", title=body.display_name or "Learner profile", status="active", payload=payload)
        db.add(row)
    db.commit()
    db.refresh(row)
    return _view(row)


@router.post("/goals")
def create_goal(body: GoalInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    target = body.target_date
    if target and target.tzinfo is None:
        raise HTTPException(422, "target_date must include a timezone")
    row = Resource(
        owner_id=owner_id,
        resource_type="learner_goal",
        title=body.title,
        status="active",
        payload={**body.model_dump(mode="json"), "created_at": iso_now(), "progress": 0},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _view(row)


@router.get("/goals")
def list_goals(include_completed: bool = False, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    query = select(Resource).where(Resource.resource_type == "learner_goal", Resource.owner_id == principal["user_id"])
    if not include_completed:
        query = query.where(Resource.status == "active")
    rows = db.scalars(query.order_by(Resource.updated_at.asc())).all()
    return [_view(row) for row in rows]


@router.post("/activity", status_code=201)
def record_activity(body: ActivityEventInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Accept a compact learning signal; never collect raw chat transcripts or source content."""
    owner_id = principal["user_id"]
    if not activity_collection_enabled(db, owner_id):
        raise HTTPException(status_code=403, detail="Explicit consent is required for activity collection")
    occurred = body.occurred_at or utc_now()
    row = emit_activity_event(
        db,
        source=body.source,
        activity_type=body.activity_type,
        action=body.action,
        outcome=body.outcome,
        skill_tags=body.skill_tags,
        duration_seconds=body.duration_seconds,
        score=body.score,
        difficulty=body.difficulty,
        evidence_ref=body.evidence_ref,
        occurred_at=occurred,
        owner_id=owner_id,
    )
    if row is None:
        # Consent may have been revoked between the initial check and event insert.
        db.rollback()
        raise HTTPException(status_code=403, detail="Activity collection consent is no longer active")
    db.commit()
    db.refresh(row)
    return {"id": row.id, "accepted": True, "occurred_at": occurred.isoformat()}


@router.get("/activity")
def list_activity(
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    principal=Depends(require_local_access),
):
    cutoff = utc_now() - timedelta(days=days)
    return _activity_events(db, cutoff, limit, principal["user_id"])


def build_learner_state(db: Session, days: int = 90, owner_id: str = "local") -> dict:
    cutoff = utc_now() - timedelta(days=days)
    events = _activity_events(db, cutoff, 5000, owner_id)
    skills: dict[str, dict] = {}
    sources: dict[str, int] = {}
    meaningful = 0
    active_days: set[str] = set()
    for event in events:
        source = event.get("source", "unknown")
        sources[source] = sources.get(source, 0) + 1
        stamp = str(event.get("occurred_at", ""))[:10]
        if stamp:
            active_days.add(stamp)
        if event.get("outcome") in {"completed", "passed", "failed", "submitted", "reviewed"}:
            meaningful += 1
        for tag in event.get("skill_tags", []):
            state = skills.setdefault(tag, {"assessments": [], "attempts": 0, "completed": 0, "last_activity": None})
            state["attempts"] += 1
            if event.get("outcome") in {"completed", "passed", "submitted"}:
                state["completed"] += 1
            if event.get("score") is not None:
                state["assessments"].append(float(event["score"]))
            if not state["last_activity"] or stamp > state["last_activity"]:
                state["last_activity"] = stamp
    skill_views = {}
    for tag, state in skills.items():
        scores = state["assessments"]
        skill_views[tag] = {
            "assessment_count": len(scores),
            "average_assessment_score": round(sum(scores) / len(scores), 1) if scores else None,
            "attempts": state["attempts"],
            "completed_activities": state["completed"],
            "last_activity": state["last_activity"],
            "mastery_status": (
                "developing" if len(scores) >= 2 and sum(scores) / len(scores) < 65
                else "promising" if len(scores) >= 2 and sum(scores) / len(scores) >= 80
                else "insufficient_evidence"
            ),
            "confidence": "moderate" if len(scores) >= 3 else "low" if scores else "none",
        }
    total_minutes = sum(int(e.get("duration_seconds") or 0) for e in events) // 60
    return {
        "window_days": days,
        "event_count": len(events),
        "meaningful_activity_count": meaningful,
        "active_days": len(active_days),
        "minutes_recorded": total_minutes,
        "activity_by_source": sources,
        "skills": skill_views,
        "evidence_policy": "Time and clicks indicate participation, not mastery. Mastery labels require repeated scored evidence.",
        "data_quality": "limited" if len(events) < 5 else "emerging" if len(events) < 20 else "established",
        "generated_at": iso_now(),
    }


@router.get("/learner-state")
def learner_state(days: int = Query(default=90, ge=7, le=365), db: Session = Depends(get_db), principal=Depends(require_local_access)):
    return build_learner_state(db, days, principal["user_id"])


def _recommend_next(db: Session, owner_id: str = "local") -> dict:
    profile_row = _profile(db, owner_id)
    profile = profile_row.payload if profile_row else {}
    state = build_learner_state(db, owner_id=owner_id)
    goals = db.scalars(
        select(Resource).where(Resource.resource_type == "learner_goal", Resource.owner_id == owner_id, Resource.status == "active").order_by(Resource.updated_at.asc())
    ).all()

    if not profile.get("configured"):
        return {
            "action_type": "configure_profile",
            "title": "Tell Companion OS what you want to achieve",
            "description": "Set your interests, current experience and realistic daily availability before a personalized plan is created.",
            "reason": "The system does not yet have enough declared intent to prioritize activities responsibly.",
            "estimated_minutes": 5,
            "confidence": "high",
            "requires_user_confirmation": True,
        }

    if not goals:
        return {
            "action_type": "define_goal",
            "title": "Choose one meaningful learning or development goal",
            "description": "Start with one outcome you care about. Companion OS can then break it into skills and activities.",
            "reason": "Recommendations need a direction; interests alone are not a measurable objective.",
            "estimated_minutes": 5,
            "confidence": "high",
            "requires_user_confirmation": True,
        }

    skill_gaps = [
        (tag, info) for tag, info in state["skills"].items()
        if info["mastery_status"] == "developing"
    ]
    if skill_gaps:
        tag, info = sorted(skill_gaps, key=lambda item: (item[1]["average_assessment_score"], -item[1]["assessment_count"]))[0]
        return {
            "action_type": "targeted_practice",
            "title": f"Strengthen {tag}",
            "description": f"Complete a short targeted practice set, then reassess the concept. Current evidence shows an average score of {info['average_assessment_score']}% across {info['assessment_count']} assessments.",
            "reason": "Repeated scored evidence indicates this skill is currently a learning bottleneck.",
            "skill_tags": [tag],
            "estimated_minutes": min(30, max(15, profile.get("available_minutes_per_day", 90) // 3)),
            "confidence": info["confidence"],
            "requires_user_confirmation": True,
        }

    if state["event_count"] < 5:
        return {
            "action_type": "baseline_diagnostic",
            "title": "Complete a short baseline activity",
            "description": "Try a beginner-friendly lesson or diagnostic challenge in one of your selected interests. This gives the system evidence to personalize future recommendations.",
            "reason": "There is not enough observed participation or assessment evidence to infer your current skill level.",
            "estimated_minutes": 20,
            "confidence": "low",
            "requires_user_confirmation": True,
        }

    goal = goals[0]
    tags = (goal.payload or {}).get("skill_tags", [])
    return {
        "action_type": "goal_progress",
        "title": f"Make progress on: {goal.title}",
        "description": (goal.payload or {}).get("description") or "Choose the next small activity that advances this goal.",
        "reason": "This action is aligned with your active goal and current learner profile. The system will refine the activity as more assessment evidence arrives.",
        "skill_tags": tags,
        "estimated_minutes": min(45, profile.get("available_minutes_per_day", 90)),
        "confidence": "low" if state["data_quality"] != "established" else "moderate",
        "requires_user_confirmation": True,
    }


@router.get("/next-action")
def next_action(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    recommendation = _recommend_next(db, owner_id)
    row = Resource(
        owner_id=owner_id,
        resource_type="daily_recommendation",
        title=recommendation["title"],
        status="proposed",
        payload={**recommendation, "generated_at": iso_now(), "state_snapshot": build_learner_state(db, owner_id=owner_id)["data_quality"]},
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"recommendation_id": row.id, **recommendation}


@router.post("/recommendations/{recommendation_id}/feedback")
def recommendation_feedback(recommendation_id: int, body: RecommendationFeedback, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _resource(db, "daily_recommendation", recommendation_id, principal["user_id"])
    history = list((row.payload or {}).get("feedback_history", []))
    history.append({"feedback": body.feedback, "note": body.note.strip(), "recorded_at": iso_now()})
    row.payload = {**(row.payload or {}), "feedback_history": history[-20:], "latest_feedback": body.feedback}
    row.status = "dismissed" if body.feedback in {"not_relevant", "already_done"} else "accepted" if body.feedback == "helpful" else "snoozed" if body.feedback == "snooze" else "adjustment_requested"
    db.commit()
    return {"recommendation_id": row.id, "status": row.status, "feedback_recorded": True}
