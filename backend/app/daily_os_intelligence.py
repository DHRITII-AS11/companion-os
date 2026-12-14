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


@router.get("/export")
def export_learner_data(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Export the authenticated learner's profile, goals, consent and recent activity view."""
    owner_id = principal["user_id"]
    consent = _consent(db, owner_id)
    profile = _profile(db, owner_id)
    goals = db.scalars(
        select(Resource)
        .where(Resource.resource_type == "learner_goal", Resource.owner_id == owner_id)
        .order_by(Resource.created_at.asc())
    ).all()
    activity = _activity_events(
        db, utc_now() - timedelta(days=30), limit=100, owner_id=owner_id
    )
    return {
        "export_type": "daily_os_learner_data",
        "generated_at": iso_now(),
        "scope": [
            "learner profile",
            "learner-authored goals",
            "analytics consent and retention preference",
            "up to 100 activity events from the most recent 30 days, when consent is enabled",
        ],
        "profile": _view(profile) if profile else {
            "configured": False, "experience_level": "beginner",
            "available_minutes_per_day": 90,
        },
        "goals": [_view(goal) for goal in goals],
        "consent": {
            "analytics_enabled": bool(consent and consent.analytics_enabled),
            "retention_days": consent.retention_days if consent else 365,
            "policy_version": consent.policy_version if consent else "1",
        },
        "activity": activity,
        "activity_included": bool(consent and consent.analytics_enabled),
        "limitations": [
            "This is a scoped learner-data export, not a full account or database export.",
            "Chat transcripts, credentials, source code, lesson content and model training rows are excluded.",
            "Activity is limited to the latest 30 days and at most 100 events.",
        ],
    }


@router.delete("/activity")
def delete_activity_data(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Permanently remove only this principal's behavioural evidence and derivatives."""
    owner_id = principal["user_id"]
    normalized = db.scalars(select(ActivityEvent).where(ActivityEvent.owner_id == owner_id)).all()
    legacy = db.scalars(select(Resource).where(Resource.resource_type == "activity_event", Resource.owner_id == owner_id)).all()
    recommendations = db.scalars(select(Resource).where(Resource.resource_type == "daily_recommendation", Resource.owner_id == owner_id)).all()
    schedules = db.scalars(select(Resource).where(Resource.resource_type == "daily_schedule", Resource.owner_id == owner_id)).all()
    models = db.scalars(select(Resource).where(Resource.resource_type == "daily_os_model", Resource.owner_id == owner_id)).all()
    for row in [*normalized, *legacy, *recommendations, *schedules, *models]:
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
        "derived_schedules_deleted": len(schedules),
        "trained_models_deleted": len(models),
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
    """Estimate skill state from scored evidence without treating participation as mastery.

    The reported raw mean remains available for transparency. A separate recency-
    weighted estimate uses a weak 70-point prior and a 45-day half-life; confidence
    is driven by sample count and evidence freshness, not time-on-platform.
    """
    cutoff = utc_now() - timedelta(days=days)
    now = utc_now()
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
                try:
                    score = float(event["score"])
                    occurred = datetime.fromisoformat(str(event.get("occurred_at", "")).replace("Z", "+00:00"))
                    if occurred.tzinfo is None:
                        occurred = occurred.replace(tzinfo=timezone.utc)
                    state["assessments"].append((occurred, score, source))
                except (TypeError, ValueError):
                    pass
            if not state["last_activity"] or stamp > state["last_activity"]:
                state["last_activity"] = stamp

    skill_views = {}
    knowledge_gaps = []
    for tag, state in skills.items():
        assessments = sorted(state["assessments"], key=lambda item: item[0])
        scores = [item[1] for item in assessments]
        average = sum(scores) / len(scores) if scores else None
        last_assessment = assessments[-1][0] if assessments else None
        age_days = max(0, (now - last_assessment).days) if last_assessment else None
        weighted_sum = 70.0 * 2.0
        weight_total = 2.0
        for occurred, score, _source in assessments:
            age = max(0.0, (now - occurred).total_seconds() / 86400)
            weight = 0.5 ** (age / 45.0)
            weighted_sum += score * weight
            weight_total += weight
        estimate = weighted_sum / weight_total if assessments else None

        if len(scores) < 2:
            gap_kind = "insufficient_evidence"
        elif average < 65:
            gap_kind = "needs_support"
        elif age_days is not None and age_days > 21:
            gap_kind = "review_due"
        else:
            gap_kind = "monitor"

        score_trend = None
        if len(scores) >= 4:
            midpoint = len(scores) // 2
            older = scores[:midpoint]
            recent = scores[midpoint:]
            score_trend = round(sum(recent) / len(recent) - sum(older) / len(older), 1)

        sample_confidence = min(1.0, len(scores) / 8.0)
        freshness_confidence = max(0.25, 1.0 - (age_days or 0) / 120.0) if scores else 0.0
        confidence_score = round(sample_confidence * freshness_confidence, 3)
        confidence = "none" if not scores else "low" if len(scores) < 4 or confidence_score < 0.35 else "moderate" if len(scores) < 8 or confidence_score < 0.75 else "high"
        skill_views[tag] = {
            "assessment_count": len(scores),
            "knowledge_gap": gap_kind,
            "score_trend": score_trend,
            "average_assessment_score": round(average, 1) if average is not None else None,
            "mastery_estimate": round(estimate, 1) if estimate is not None else None,
            "confidence_score": confidence_score,
            "attempts": state["attempts"],
            "completed_activities": state["completed"],
            "last_activity": state["last_activity"],
            "last_assessment_at": last_assessment.isoformat() if last_assessment else None,
            "evidence_age_days": age_days,
            "mastery_status": (
                "developing" if len(scores) >= 2 and average < 65
                else "promising" if len(scores) >= 2 and average >= 80
                else "insufficient_evidence"
            ),
            "confidence": confidence,
            "estimation_method": "45-day recency-weighted mean with a weak 70-point prior",
        }
        if gap_kind != "monitor":
            knowledge_gaps.append({
                "skill": tag, "gap": gap_kind, "assessment_count": len(scores),
                "average_score": round(average, 1) if average is not None else None,
                "mastery_estimate": round(estimate, 1) if estimate is not None else None,
                "last_activity": state["last_activity"], "score_trend": score_trend,
                "confidence": confidence,
            })
    total_minutes = sum(int(event.get("duration_seconds") or 0) for event in events) // 60
    return {
        "window_days": days,
        "knowledge_gaps": knowledge_gaps,
        "event_count": len(events),
        "meaningful_activity_count": meaningful,
        "active_days": len(active_days),
        "minutes_recorded": total_minutes,
        "activity_by_source": sources,
        "skills": skill_views,
        "evidence_policy": "Time and clicks indicate participation, not mastery. Estimates use repeated scored evidence, recency weighting and an explicit low-evidence prior.",
        "data_quality": "limited" if len(events) < 5 else "emerging" if len(events) < 20 else "established",
        "generated_at": iso_now(),
    }

@router.get("/learner-state")
def learner_state(days: int = Query(default=90, ge=7, le=365), db: Session = Depends(get_db), principal=Depends(require_local_access)):
    return build_learner_state(db, days, principal["user_id"])


def _rank_recommendations(db: Session, owner_id: str = "local") -> list[dict]:
    """Rank candidate actions using evidence severity, goal priority, deadline and capacity."""
    def workflow_target(action: str) -> dict:
        section = {
            "configure_profile": "Daily OS", "define_goal": "Daily OS",
            "baseline_diagnostic": "Academy", "diagnostic": "Engineering Arena",
            "targeted_practice": "Engineering Arena", "revision": "Academy",
            "goal_progress": "Workspaces",
        }.get(action, "Daily OS")
        return {"section": section, "action": "Open the relevant platform workflow"}

    profile_row = _profile(db, owner_id)
    profile = profile_row.payload if profile_row else {}
    if not profile.get("configured"):
        return [{
            "action_type": "configure_profile",
            "title": "Tell Companion OS what you want to achieve",
            "description": "Set your interests, current experience and realistic daily availability before a personalized plan is created.",
            "reason": "Declared intent and capacity are required before personalization.",
            "estimated_minutes": 5, "confidence": "high", "ranking_score": 100,
            "explanation": {"signals": ["profile_missing"], "tradeoff": "A short setup step prevents poorly targeted recommendations."},
            "workflow_target": workflow_target("configure_profile"),
            "requires_user_confirmation": True,
        }]
    goals = db.scalars(select(Resource).where(
        Resource.resource_type == "learner_goal", Resource.owner_id == owner_id,
        Resource.status == "active"
    ).order_by(Resource.updated_at.asc())).all()
    if not goals:
        return [{
            "action_type": "define_goal",
            "title": "Choose one meaningful learning or development goal",
            "description": "Start with one outcome you care about. Companion OS can then break it into skills and activities.",
            "reason": "Interests alone are not a measurable objective.",
            "estimated_minutes": 5, "confidence": "high", "ranking_score": 100,
            "explanation": {"signals": ["no_active_goal"], "tradeoff": "A goal is needed to align the next learning action."},
            "workflow_target": workflow_target("define_goal"),
            "requires_user_confirmation": True,
        }]

    state = build_learner_state(db, owner_id=owner_id)
    budget = max(15, min(960, int(profile.get("available_minutes_per_day", 90))))
    candidates: list[dict] = []
    if state["event_count"] < 5:
        candidates.append({
            "action_type": "baseline_diagnostic",
            "title": "Complete a short baseline activity",
            "description": "Try a beginner-friendly lesson or diagnostic challenge in one of your selected interests.",
            "reason": "There is not enough observed activity or scored evidence to infer current skill level.",
            "estimated_minutes": min(20, budget), "confidence": "low", "ranking_score": 80,
            "explanation": {"signals": ["limited_activity_evidence"], "tradeoff": "A diagnostic is more useful than assuming proficiency from declared interests."},
            "requires_user_confirmation": True,
        })

    for tag, info in state["skills"].items():
        gap = info.get("knowledge_gap")
        if gap not in {"needs_support", "review_due", "insufficient_evidence"}:
            continue
        if gap == "needs_support":
            score = 95 - min(20, float(info.get("average_assessment_score") or 0) / 5)
            action, title = "targeted_practice", f"Strengthen {tag}"
            description = f"Complete targeted practice, then reassess. Current mean: {info['average_assessment_score']}% across {info['assessment_count']} scored assessments."
            reason = "Repeated low assessment results identify this skill as a current learning bottleneck."
        elif gap == "review_due":
            score = 72
            action, title = "revision", f"Refresh {tag}"
            description = f"Use a short spaced-retrieval session, then verify retention with a fresh assessment."
            reason = "The last scored evidence is stale; retrieval practice is preferable to assuming retained mastery."
        else:
            score = 60
            action, title = "diagnostic", f"Check your understanding of {tag}"
            description = "Complete a short diagnostic before increasing difficulty."
            reason = "There is not enough repeated scored evidence to estimate this skill reliably."
        candidates.append({
            "action_type": action, "title": title, "description": description, "reason": reason,
            "skill_tags": [tag], "estimated_minutes": min(30, max(15, budget // 3)),
            "confidence": info.get("confidence", "low"), "ranking_score": round(score, 2),
            "explanation": {"signals": [gap, f"{info.get('assessment_count', 0)} scored assessments"],
                            "mastery_estimate": info.get("mastery_estimate"),
                            "tradeoff": "Evidence quality and recency are prioritized over activity volume."},
            "requires_user_confirmation": True,
        })

    priority_weight = {"low": 42, "normal": 52, "high": 64, "critical": 76}
    now = utc_now()
    for goal in goals:
        payload = goal.payload or {}
        score = float(priority_weight.get(payload.get("priority", "normal"), 52))
        deadline = payload.get("target_date")
        deadline_days = None
        if deadline:
            try:
                due = datetime.fromisoformat(str(deadline).replace("Z", "+00:00"))
                if due.tzinfo is None:
                    due = due.replace(tzinfo=timezone.utc)
                deadline_days = (due - now).total_seconds() / 86400
                score += 20 if deadline_days <= 3 else 14 if deadline_days <= 7 else 8 if deadline_days <= 21 else 0
            except ValueError:
                deadline_days = None
        tags = payload.get("skill_tags", [])
        candidates.append({
            "action_type": "goal_progress", "title": f"Make progress on: {goal.title}",
            "description": payload.get("description") or "Choose the next small activity that advances this goal.",
            "reason": "This action advances an active learner-defined goal and respects its declared priority and deadline.",
            "skill_tags": tags, "estimated_minutes": min(45, budget),
            "confidence": "moderate" if state["data_quality"] == "established" else "low",
            "ranking_score": round(score, 2),
            "explanation": {"signals": [f"goal_priority:{payload.get('priority', 'normal')}"],
                            "deadline_days": round(deadline_days, 1) if deadline_days is not None else None,
                            "tradeoff": "Goal urgency is balanced against current evidence-based skill gaps."},
            "requires_user_confirmation": True,
        })

    for candidate in candidates:
        candidate["workflow_target"] = workflow_target(candidate["action_type"])
    candidates.sort(key=lambda item: (-item["ranking_score"], item["estimated_minutes"], item["title"]))
    for index, candidate in enumerate(candidates):
        candidate["rank"] = index + 1
    return candidates


def _recommend_next(db: Session, owner_id: str = "local") -> dict:
    ranked = _rank_recommendations(db, owner_id)
    if not ranked:
        return {
            "action_type": "baseline_diagnostic", "title": "Complete a short baseline activity",
            "description": "Collect initial evidence before making stronger recommendations.",
            "reason": "There are no ranked actions yet.", "estimated_minutes": 20,
            "confidence": "low", "requires_user_confirmation": True,
        }
    return ranked[0]

@router.get("/next-action")
def next_action(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    ranked = _rank_recommendations(db, owner_id)
    recommendation = ranked[0] if ranked else _recommend_next(db, owner_id)
    alternatives = ranked[1:4]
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
    return {"recommendation_id": row.id, **recommendation, "alternatives": alternatives,
            "ranking_method": "evidence severity + goal priority + deadline urgency + daily capacity"}


@router.post("/recommendations/{recommendation_id}/feedback")
def recommendation_feedback(recommendation_id: int, body: RecommendationFeedback, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _resource(db, "daily_recommendation", recommendation_id, principal["user_id"])
    history = list((row.payload or {}).get("feedback_history", []))
    history.append({"feedback": body.feedback, "note": body.note.strip(), "recorded_at": iso_now()})
    row.payload = {**(row.payload or {}), "feedback_history": history[-20:], "latest_feedback": body.feedback}
    row.status = "dismissed" if body.feedback in {"not_relevant", "already_done"} else "accepted" if body.feedback == "helpful" else "snoozed" if body.feedback == "snooze" else "adjustment_requested"
    db.commit()
    return {"recommendation_id": row.id, "status": row.status, "feedback_recorded": True}


class ScheduleItemFeedback(BaseModel):
    feedback: Literal["completed", "missed", "skipped"]


def _adaptive_schedule_plan(db: Session, owner_id: str, horizon_days: int = 7) -> dict:
    """Build an explainable, capacity-bounded schedule from goals and observed evidence."""
    profile_row = _profile(db, owner_id)
    profile = profile_row.payload if profile_row else {}
    if not profile.get("configured"):
        return {"configured": False, "reason": "Configure a learner profile before scheduling.",
                "days": [], "horizon_days": horizon_days}
    goals = db.scalars(select(Resource).where(
        Resource.resource_type == "learner_goal", Resource.owner_id == owner_id,
        Resource.status == "active"
    ).order_by(Resource.updated_at.asc())).all()
    state = build_learner_state(db, owner_id=owner_id)
    budget = max(15, min(960, int(profile.get("available_minutes_per_day", 90))))
    allowed_days = set(profile.get("available_days") or range(7))
    templates = []
    for skill, info in sorted(state["skills"].items(),
                              key=lambda pair: (pair[1].get("average_assessment_score") or 101,
                                                pair[1].get("last_activity") or "")):
        gap = info.get("knowledge_gap")
        if gap == "needs_support":
            templates.append({
                "action_type": "targeted_practice", "title": f"Strengthen {skill}",
                "estimated_minutes": min(30, max(15, budget // 3)),
                "skill_tags": [skill], "ranking_score": 90,
                "reason": "Repeated scored evidence identifies this skill as a current bottleneck."
            })
        elif gap in {"insufficient_evidence", "review_due"}:
            templates.append({
                "action_type": "diagnostic" if gap == "insufficient_evidence" else "revision",
                "title": f"{'Check your understanding of' if gap == 'insufficient_evidence' else 'Review'} {skill}",
                "estimated_minutes": min(20, max(15, budget // 4)),
                "skill_tags": [skill], "ranking_score": 68 if gap == "review_due" else 58,
                "reason": "The available evidence is insufficient or stale; reassess before increasing difficulty."
            })
    for goal in goals:
        payload = goal.payload or {}
        priority = {"low": 42, "normal": 52, "high": 64, "critical": 76}.get(payload.get("priority", "normal"), 52)
        deadline = payload.get("target_date")
        if deadline:
            try:
                due = datetime.fromisoformat(str(deadline).replace("Z", "+00:00"))
                if due.tzinfo is None:
                    due = due.replace(tzinfo=timezone.utc)
                days_left = (due - utc_now()).total_seconds() / 86400
                priority += 20 if days_left <= 3 else 14 if days_left <= 7 else 8 if days_left <= 21 else 0
            except ValueError:
                pass
        templates.append({
            "action_type": "goal_progress", "title": f"Advance: {goal.title}",
            "estimated_minutes": min(45, max(15, budget // 2)),
            "skill_tags": payload.get("skill_tags", []), "ranking_score": priority,
            "reason": "This session advances an active learner-defined goal, ranked by priority and deadline."
        })
    templates.sort(key=lambda item: -item.get("ranking_score", 50))
    if not templates:
        templates.append({
            "action_type": "baseline_diagnostic", "title": "Complete a short baseline activity",
            "estimated_minutes": min(20, budget),
            "skill_tags": [], "reason": "Collect initial evidence before making stronger recommendations."
        })

    today = utc_now().date()
    days = []
    template_index = 0
    for offset in range(horizon_days):
        current = today + timedelta(days=offset)
        if current.weekday() not in allowed_days:
            continue
        blocks = []
        remaining = budget
        # At most two focused blocks per day; reserve capacity rather than filling every minute.
        for _ in range(2):
            if template_index >= len(templates):
                break
            template = templates[template_index]
            duration = min(int(template["estimated_minutes"]), remaining)
            if duration < 15:
                break
            blocks.append({
                **template,
                "id": f"{current.isoformat()}-{len(blocks) + 1}",
                "estimated_minutes": duration,
                "status": "planned",
            })
            remaining -= duration
            template_index += 1
        days.append({
            "date": current.isoformat(), "weekday": current.strftime("%A"),
            "available_minutes": budget, "planned_minutes": budget - remaining,
            "blocks": blocks,
        })
    planned = sum(day["planned_minutes"] for day in days)
    capacity = len(days) * budget
    return {
        "configured": True, "generated_at": iso_now(), "timezone": "UTC",
        "horizon_days": horizon_days, "daily_capacity_minutes": budget,
        "scheduled_days": len(days), "days": days,
        "planned_minutes": planned, "available_capacity_minutes": capacity,
        "capacity_utilization": round(planned / capacity, 3) if capacity else 0,
        "deferred_items": [],
        "planning_policy": "Evidence severity, goal priority and deadline urgency are ranked within daily capacity; unused time is intentionally left free.",
    }


@router.post("/schedule/generate")
def generate_adaptive_schedule(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    plan = _adaptive_schedule_plan(db, owner_id)
    row = Resource(owner_id=owner_id, resource_type="daily_schedule",
                   title="Adaptive learning schedule", status="active", payload=plan)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"schedule_id": row.id, **plan}


@router.get("/schedule")
def get_adaptive_schedule(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = db.scalar(select(Resource).where(
        Resource.resource_type == "daily_schedule", Resource.owner_id == principal["user_id"]
    ).order_by(Resource.updated_at.desc(), Resource.id.desc()))
    return {"configured": False, "days": []} if row is None else {"schedule_id": row.id, **(row.payload or {})}


@router.post("/schedule/{schedule_id}/items/{item_id}/feedback")
def schedule_item_feedback(schedule_id: int, item_id: str, body: ScheduleItemFeedback,
                           db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    row = _resource(db, "daily_schedule", schedule_id, owner_id)
    plan = dict(row.payload or {})
    days = [dict(day) for day in plan.get("days", [])]
    found = None
    source_day = None
    for day in days:
        for block in day.get("blocks", []):
            if block.get("id") == item_id:
                found, source_day = block, day
                break
        if found:
            break
    if found is None:
        raise HTTPException(status_code=404, detail="Scheduled item not found")
    if found.get("status") == body.feedback:
        return {"schedule_id": schedule_id, "item_id": item_id, "feedback": body.feedback,
                "schedule": plan, "idempotent": True}
    if body.feedback == "missed":
        source_day["blocks"] = [b for b in source_day["blocks"] if b.get("id") != item_id]
        moved = False
        for target_day in days:
            if target_day["date"] <= source_day["date"]:
                continue
            free = int(target_day.get("available_minutes", 0)) - int(target_day.get("planned_minutes", 0))
            if free >= int(found.get("estimated_minutes", 15)):
                found["id"] = f"{target_day['date']}-{len(target_day['blocks']) + 1}-r"
                found["status"] = "planned"
                found["rescheduled_from"] = source_day["date"]
                target_day["blocks"].append(found)
                target_day["planned_minutes"] = int(target_day.get("planned_minutes", 0)) + int(found["estimated_minutes"])
                moved = True
                break
        if not moved:
            found["status"] = "deferred"
            deferred = list(plan.get("deferred_items", []))
            deferred.append({**found, "deferred_at": iso_now(), "reason": "No remaining day has enough free capacity."})
            plan["deferred_items"] = deferred[-100:]
    else:
        found["status"] = body.feedback
        if body.feedback == "completed":
            emit_activity_event(
                db, owner_id=owner_id, source="daily_os", activity_type="planning",
                action="scheduled_learning_task_completed", outcome="completed",
                skill_tags=found.get("skill_tags", []),
                duration_seconds=int(found.get("estimated_minutes", 0)) * 60,
                difficulty="unknown", evidence_ref=f"schedule:{schedule_id}:{item_id}",
                idempotency_key=f"schedule:{schedule_id}:{item_id}:completed",
            )
    plan["days"] = days
    plan["updated_at"] = iso_now()
    row.payload = plan
    db.commit()
    return {"schedule_id": schedule_id, "item_id": item_id, "feedback": body.feedback,
            "schedule": plan}


@router.get("/recommendations/evaluation")
def recommendation_evaluation(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    cutoff = utc_now() - timedelta(days=90)
    rows = db.scalars(select(Resource).where(
        Resource.resource_type == "daily_recommendation",
        Resource.owner_id == owner_id,
        Resource.created_at >= cutoff,
    )).all()
    totals = {"helpful": 0, "not_relevant": 0, "too_easy": 0, "too_hard": 0, "already_done": 0, "snooze": 0}
    by_action = {}
    for row in rows:
        payload = row.payload or {}
        action = payload.get("action_type", "unknown")
        bucket = by_action.setdefault(action, {"recommendations": 0, "feedback_count": 0, "helpful": 0})
        bucket["recommendations"] += 1
        for item in payload.get("feedback_history", []):
            feedback = item.get("feedback")
            if feedback in totals:
                totals[feedback] += 1
                bucket["feedback_count"] += 1
                if feedback == "helpful":
                    bucket["helpful"] += 1
    feedback_count = sum(totals.values())
    return {
        "window_days": 90, "recommendations_evaluated": len(rows),
        "feedback_count": feedback_count, "feedback_distribution": totals,
        "helpful_rate": round(totals["helpful"] / feedback_count, 3) if feedback_count else None,
        "by_action_type": by_action,
        "evaluation_note": "Explicit user feedback is a quality signal, not proof of learning gain.",
    }
