"""Evidence-based personal analytics derived from consented activity and owned goals."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import ActivityConsent, ActivityEvent, Resource, Workflow
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics & Personal Growth"])


@router.get("/personal")
def personal_analytics(days: int = Query(default=90, ge=7, le=365),
                       db: Session = Depends(get_db), principal=Depends(require_local_access)):
    now = datetime.now(timezone.utc)
    owner_id = principal["user_id"]
    consent = db.scalar(select(ActivityConsent).where(ActivityConsent.owner_id == owner_id))
    enabled = bool(consent and consent.analytics_enabled)
    cutoff = now - timedelta(days=days)
    events = db.scalars(select(ActivityEvent).where(ActivityEvent.occurred_at >= cutoff, ActivityEvent.occurred_at <= now)
                        .order_by(ActivityEvent.occurred_at.asc())).all() if enabled else []
    daily = Counter()
    by_source = Counter()
    skill_scores = defaultdict(list)
    focus_seconds = 0
    for event in events:
        day = event.occurred_at.astimezone(timezone.utc).date().isoformat()
        daily[day] += 1
        by_source[event.source] += 1
        if event.activity_type == "focus" and event.outcome in {"completed", "ended"}:
            focus_seconds += max(0, event.duration_seconds or 0)
        if event.score is not None and event.outcome in {"passed", "failed", "completed"}:
            for skill in event.skill_tags or []:
                skill_scores[str(skill)].append(float(event.score))
    day_list = [(now.date() - timedelta(days=offset)).isoformat() for offset in range(days - 1, -1, -1)]
    active = [day for day in day_list if daily[day] > 0]
    streak = 0
    start_offset = 0 if daily[now.date().isoformat()] else 1
    for offset in range(start_offset, days):
        day = (now.date() - timedelta(days=offset)).isoformat()
        if daily[day]:
            streak += 1
        else:
            break
    previous_cutoff = cutoff - timedelta(days=days)
    previous_events = db.scalars(select(ActivityEvent).where(ActivityEvent.occurred_at >= previous_cutoff,
                                                               ActivityEvent.occurred_at < cutoff, ActivityEvent.occurred_at <= cutoff)).all() if enabled else []
    delta = len(events) - len(previous_events)
    goals = db.scalars(select(Resource).where(Resource.resource_type == "goal").order_by(Resource.updated_at.desc())).all()
    goal_views = []
    for goal in goals:
        payload = goal.payload or {}
        try:
            progress = float(payload.get("progress", 0))
        except (TypeError, ValueError):
            progress = 0
        goal_views.append({"id": goal.id, "title": goal.title, "status": goal.status,
                           "progress": max(0, min(100, progress)),
                           "deadline": payload.get("deadline") or payload.get("target_date") or payload.get("due_date")})
    workflows = db.scalars(select(Workflow)).all()
    completed_workflows = sum(1 for row in workflows if row.status == "completed")
    return {
        "window_days": days,
        "consent": {"analytics_enabled": enabled, "reason": None if enabled else "Enable activity analytics to view behavioural trends."},
        "evidence": {"event_count": len(events), "active_days": len(active), "current_streak_days": streak,
                     "period_delta": delta, "period_trend": "up" if delta > 0 else "down" if delta < 0 else "steady"},
        "daily_activity": [{"date": day, "events": daily[day]} for day in day_list],
        "source_breakdown": [{"source": key, "events": value} for key, value in by_source.most_common()],
        "skill_evidence": [{"skill": key, "assessment_count": len(values),
                            "mean_score": round(sum(values) / len(values), 1),
                            "evidence_strength": "moderate" if len(values) >= 5 else "limited"}
                           for key, values in sorted(skill_scores.items())],
        "focus": {"completed_minutes": round(focus_seconds / 60, 1)},
        "goals": goal_views,
        "execution": {"missions_total": len(workflows), "missions_completed": completed_workflows},
        "quality_note": "Activity trends use consented, explicitly recorded evidence. Event counts are not measures of mastery; skill scores are reported only when scored evidence exists.",
        "generated_at": now.isoformat(),
    }
