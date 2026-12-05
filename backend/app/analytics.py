"""Transparent, deterministic longitudinal analytics (not an ML prediction claim)."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Resource, Workflow, Memory


def _date(value):
    if not value: return None
    try: return datetime.fromisoformat(value.replace("Z", "+00:00")).date()
    except (ValueError, AttributeError): return None


def growth_insights(db: Session) -> dict:
    now = datetime.now(timezone.utc).date()
    rows = db.scalars(select(Resource)).all()
    daily = Counter()
    by_type = Counter()
    completed = 0
    for row in rows:
        by_type[row.resource_type] += 1
        payload = row.payload or {}
        stamp = _date(payload.get("completed_at") or payload.get("date"))
        if stamp and now - timedelta(days=29) <= stamp <= now:
            daily[stamp.isoformat()] += 1
        if row.status in {"completed", "published", "done"} or payload.get("review_status") == "approved":
            completed += 1
    # Use explicit daily activity records only; creation timestamps are not treated as proof of work.
    values = [daily[(now - timedelta(days=i)).isoformat()] for i in range(13, -1, -1)]
    first, last = sum(values[:7]), sum(values[7:])
    delta = last - first
    trend = "improving" if delta > 0 else "declining" if delta < 0 else "steady"
    active_days = sum(1 for value in values if value > 0)
    goals = [r for r in rows if r.resource_type == "goal"]
    workflow_count = db.query(Workflow).count()
    return {
        "window_days": 14,
        "activity": [{"date": (now - timedelta(days=i)).isoformat(), "events": daily[(now - timedelta(days=i)).isoformat()]} for i in range(13, -1, -1)],
        "trend": trend,
        "weekly_delta": delta,
        "active_days": active_days,
        "completed_records": completed,
        "goal_count": len(goals),
        "workflow_count": workflow_count,
        "memory_count": db.query(Memory).count(),
        "top_resource_types": [{"type": k, "count": v} for k, v in by_type.most_common(5)],
        "forecast": {"method": "7-day moving average of explicitly dated activity", "next_7_day_estimate": round(sum(values[-7:]) / 7 * 7, 1), "confidence": "low" if active_days < 5 else "moderate", "warning": "Descriptive projection only; sparse activity is not evidence of future behaviour."},
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
