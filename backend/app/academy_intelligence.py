"""Evidence-weighted learner intelligence and non-punitive skill-retention checks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Resource
from app.security import require_local_access

router = APIRouter(prefix="/api/v4/academy/intelligence", tags=["Academy Skill Intelligence"])

DOMAIN_TRACKS = {
    "dsa": "dsa", "frontend": "frontend", "backend": "backend", "database": "database",
    "api": "api", "ml": "ml", "llm": "llm", "rag": "rag", "agents": "agents",
    "system-design": "system-design",
}
TRACK_LABELS = {
    "dsa": "DSA & Algorithms", "frontend": "Frontend Engineering", "backend": "Backend Engineering",
    "database": "Database Engineering", "api": "API Engineering", "ml": "AI & Machine Learning",
    "llm": "LLM Engineering", "rag": "RAG & Knowledge Systems", "agents": "AI Agent Engineering",
    "system-design": "System Design & Infrastructure",
}


def _date(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def _attempt_time(row: Resource) -> datetime:
    return _date(row.payload.get("created_at")) or _date(row.created_at) or datetime.min.replace(tzinfo=timezone.utc)


def _bounded_score(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
        if not __import__("math").isfinite(number):
            return None
        return max(0, min(100, round(number)))
    except (TypeError, ValueError, OverflowError):
        return None


def _score_attempt(row: Resource) -> int:
    result = row.payload.get("result", {}) if isinstance(row.payload, dict) else {}
    value = result.get("functional_score", result.get("score")) if isinstance(result, dict) else None
    score = _bounded_score(value)
    return score if score is not None else (100 if row.status == "accepted" else 0)


def build_profile(db: Session, refresh_after_days: int = 30) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    skills = db.scalars(select(Resource).where(Resource.resource_type == "skill")).all()
    attempts = db.scalars(select(Resource).where(Resource.resource_type == "engineering_attempt")).all()
    rewards = db.scalars(select(Resource).where(Resource.resource_type == "engineering_reward")).all()
    by_problem: dict[str, list[Resource]] = {}
    for attempt in attempts:
        problem_id = attempt.payload.get("problem_id")
        if problem_id:
            by_problem.setdefault(str(problem_id), []).append(attempt)
    for rows in by_problem.values():
        rows.sort(key=_attempt_time, reverse=True)

    evidence_rows = db.scalars(select(Resource).where(Resource.resource_type == "evidence_item")).all()
    verified_by_skill: dict[str, list[Resource]] = {}
    for evidence in evidence_rows:
        if evidence.status in {"reviewed", "test_verified", "completed"}:
            for name in evidence.payload.get("skills", []):
                verified_by_skill.setdefault(str(name).casefold(), []).append(evidence)

    track_data: dict[str, dict[str, Any]] = {}
    skill_rows: list[dict[str, Any]] = []
    weak_signals: list[dict[str, Any]] = []
    refreshers: list[dict[str, Any]] = []
    for skill in skills:
        payload = skill.payload or {}
        domain = str(payload.get("domain", "")).casefold()
        track_id = DOMAIN_TRACKS.get(domain, domain or "general")
        stages = payload.get("stages", {})
        if not isinstance(stages, dict):
            stages = {}
        completed_stages = sum(1 for value in stages.values() if value)
        stage_progress = round(completed_stages / 7 * 100)
        problem_id = payload.get("assessment_problem_id")
        linked_attempts = by_problem.get(str(problem_id), []) if problem_id else []
        latest_attempt = linked_attempts[0] if linked_attempts else None
        accepted = next((item for item in linked_attempts if item.status == "accepted"), None)
        assessment = payload.get("assessment") or {}
        assessment_score = None
        last_verified = None
        evidence_kinds: list[str] = []
        if accepted:
            assessment_score = _score_attempt(accepted)
            last_verified = _attempt_time(accepted)
            evidence_kinds.append("hidden-test challenge")
        elif isinstance(assessment, dict) and assessment.get("verified"):
            assessment_score = _bounded_score(
                assessment.get("functional_score", assessment.get("score", 100))
            )
            if assessment_score is not None:
                last_verified = _date(assessment.get("verified_at"))
                evidence_kinds.append("linked challenge assessment")

        title_key = skill.title.casefold()
        matching_evidence = verified_by_skill.get(title_key, [])
        submission = payload.get("submission") or {}
        approved_submission = isinstance(submission, dict) and submission.get("review_status") == "approved"
        project_score = None
        if approved_submission:
            try:
                raw_project_score = float(submission.get("score"))
                if __import__("math").isfinite(raw_project_score) and 0 <= raw_project_score <= 5:
                    project_score = _bounded_score(raw_project_score / 5 * 100)
            except (TypeError, ValueError, OverflowError):
                project_score = None
            if project_score is not None:
                last_verified = max(filter(None, [last_verified, _date(submission.get("reviewed_at"))]), default=None)
                evidence_kinds.append("reviewed practical project")
        elif matching_evidence:
            evidence_kinds.append("verified portfolio evidence")
            evidence_dates = [_date(item.payload.get("verified_at")) or _date(item.created_at) for item in matching_evidence]
            last_verified = max(filter(None, [last_verified, *evidence_dates]), default=None)
        approved_submission = approved_submission and project_score is not None

        # Lesson completion is shown separately; it cannot independently establish mastery.
        independent_scores = []
        if assessment_score is not None:
            independent_scores.append((assessment_score, 0.65))
        if project_score is not None:
            independent_scores.append((project_score, 0.35 if assessment_score is not None else 1.0))
        if independent_scores:
            total_weight = sum(weight for _, weight in independent_scores)
            competency = round(sum(score * weight for score, weight in independent_scores) / total_weight)
            confidence = "high" if assessment_score is not None and project_score is not None else "medium"
            state = "demonstrated"
        else:
            competency = None
            confidence = "insufficient-evidence"
            state = "learning" if completed_stages else "not-started"

        days_since = (now - last_verified).days if last_verified else None
        refresh_due = bool(last_verified and days_since is not None and days_since >= refresh_after_days)
        if refresh_due:
            refreshers.append({
                "skill_id": skill.id, "skill": skill.title, "track_id": track_id,
                "last_verified_at": last_verified.isoformat(), "days_since_verification": days_since,
                "reason": f"No verified use for {days_since} days. A short retention check is recommended; XP is never removed.",
                "problem_id": problem_id,
            })
        if competency is not None and competency < 70:
            weak_signals.append({"skill_id": skill.id, "skill": skill.title, "track_id": track_id, "score": competency, "signal": "Recent independent assessment or reviewed project is below 70%."})
        if latest_attempt and latest_attempt.status != "accepted":
            weak_signals.append({"skill_id": skill.id, "skill": skill.title, "track_id": track_id, "score": _score_attempt(latest_attempt), "signal": f"Latest linked challenge attempt is {latest_attempt.status}; inspect its failed cases before relying on older evidence."})
        if completed_stages >= 5 and assessment_score is None:
            weak_signals.append({"skill_id": skill.id, "skill": skill.title, "track_id": track_id, "score": None, "signal": "Learning stages are complete, but independent assessment evidence is missing."})

        stage_order = ["understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate"]
        next_stage = next((stage for stage in stage_order if not stages.get(stage)), None)
        recommended_action = (
            "Revise the latest linked challenge attempt and inspect failed test cases." if latest_attempt and latest_attempt.status != "accepted"
            else "Complete the linked Engineering Arena assessment." if assessment_score is None and problem_id
            else "Revise the linked challenge and review the failed test cases." if assessment_score is not None and assessment_score < 100
            else "Complete and submit the practical project for review." if not approved_submission and completed_stages >= 5
            else "Attempt an unfamiliar challenge to strengthen transfer and retention." if competency is not None
            else f"Complete the {next_stage.title()} stage and record concrete evidence." if next_stage
            else "Complete an independent assessment to verify demonstrated capability."
        )
        if latest_attempt and latest_attempt.status != "accepted":
            priority_score, priority_reason = 100, "A recent challenge attempt did not pass; close the feedback loop first."
        elif competency is not None and competency < 70:
            priority_score, priority_reason = 90, "Verified evidence currently indicates a skill gap below the 70% target."
        elif refresh_due:
            priority_score, priority_reason = 80, "Previously verified capability is due for a non-punitive retention check."
        elif completed_stages >= 5 and assessment_score is None:
            priority_score, priority_reason = 75, "Learning progress is high but independent assessment evidence is still missing."
        elif state == "not-started":
            priority_score, priority_reason = 55, "This skill has not been started; begin with its first guided stage."
        elif state == "learning":
            priority_score, priority_reason = 50, "Continue the next incomplete stage and collect evidence."
        else:
            priority_score, priority_reason = 30, "Strengthen transfer with a new challenge or practical project."
        item = {
            "skill_id": skill.id, "skill": skill.title, "path_id": payload.get("path_id"),
            "assessment_problem_id": problem_id, "track_id": track_id, "track": TRACK_LABELS.get(track_id, track_id.replace("-", " ").title()),
            "status": skill.status, "stage_progress_percent": stage_progress,
            "completed_stages": completed_stages, "total_stages": 7,
            "competency_score": competency, "confidence": confidence, "state": state,
            "assessment_score": assessment_score, "project_score": project_score,
            "latest_attempt_status": latest_attempt.status if latest_attempt else None,
            "evidence": evidence_kinds, "last_verified_at": last_verified.isoformat() if last_verified else None,
            "days_since_verification": days_since, "refresh_due": refresh_due,
            "next_stage": next_stage, "recommended_action": recommended_action,
            "priority_score": priority_score, "priority_reason": priority_reason,
        }
        skill_rows.append(item)
        data = track_data.setdefault(track_id, {"track_id": track_id, "track": item["track"], "skills": [], "scores": [], "verified_count": 0})
        data["skills"].append(item)
        if competency is not None:
            data["scores"].append(competency)
            data["verified_count"] += 1

    tracks = []
    for data in track_data.values():
        scores = data.pop("scores")
        data["competency_score"] = round(sum(scores) / len(scores)) if scores else None
        data["confidence"] = "medium" if len(scores) >= 2 else "low" if scores else "insufficient-evidence"
        data["skills_in_progress"] = sum(1 for item in data["skills"] if item["state"] == "learning")
        tracks.append(data)
    tracks.sort(key=lambda item: (item["competency_score"] is None, -(item["competency_score"] or 0), item["track"]))
    weak_signals.sort(key=lambda item: (item["score"] is not None, item["score"] if item["score"] is not None else -1))
    refreshers.sort(key=lambda item: item["days_since_verification"], reverse=True)
    next_actions = [
        {
            "skill_id": item["skill_id"], "skill": item["skill"], "track": item["track"],
            "action": item["recommended_action"], "priority_score": item["priority_score"],
            "reason": item["priority_reason"], "next_stage": item["next_stage"],
            "competency_score": item["competency_score"], "stage_progress_percent": item["stage_progress_percent"],
        }
        for item in sorted(
            skill_rows,
            key=lambda item: (-item["priority_score"], item["competency_score"] if item["competency_score"] is not None else 101, -item["stage_progress_percent"]),
        )[:5]
    ]
    return {
        "generated_at": now.isoformat(), "refresh_after_days": refresh_after_days,
        "tracks": tracks, "skills": skill_rows, "weakness_signals": weak_signals,
        "retention_refreshers": refreshers, "recommended_next_actions": next_actions,
        "principles": [
            "Lesson completion is progress, not proof of competence.",
            "Competency scores use accepted hidden-test assessments and reviewed project evidence.",
            "Missing evidence is reported as insufficient rather than guessed.",
            "Skill retention reminders never remove XP or completed progress.",
        ],
    }


class RefreshRequest(BaseModel):
    note: str = Field(default="", max_length=1000)


@router.get("")
def intelligence_profile(refresh_after_days: int = 30, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if refresh_after_days < 7 or refresh_after_days > 365:
        raise HTTPException(422, "refresh_after_days must be between 7 and 365")
    return build_profile(db, refresh_after_days)


@router.post("/skills/{skill_id}/refresh")
def request_refresh(skill_id: int, body: RefreshRequest, db: Session = Depends(get_db), _=Depends(require_local_access)):
    skill = db.get(Resource, skill_id)
    if not skill or skill.resource_type != "skill":
        raise HTTPException(404, "Academy skill not found")
    problem_id = skill.payload.get("assessment_problem_id")
    existing = db.scalar(select(Resource).where(
        Resource.resource_type == "skill_refresh",
        Resource.payload["skill_id"].as_integer() == skill.id,
        Resource.status == "pending",
    ).order_by(Resource.created_at.desc()))
    if existing:
        return {"id": existing.id, "status": existing.status, "skill_id": skill.id, "problem_id": problem_id,
                "xp_impact": 0, "message": "A retention check is already pending. Existing XP and progress are unchanged."}
    row = Resource(
        resource_type="skill_refresh", title=f"Retention check: {skill.title}", status="pending",
        payload={"skill_id": skill.id, "skill": skill.title, "problem_id": problem_id,
                 "note": body.note.strip(), "requested_at": datetime.now(timezone.utc).isoformat(),
                 "xp_impact": 0, "purpose": "non-punitive-skill-retention-check"},
    )
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "status": row.status, "skill_id": skill.id, "problem_id": problem_id,
            "xp_impact": 0, "message": "Retention check queued. Existing XP and progress are unchanged."}


def compare_assessment_performance(current: float, previous: float | None) -> dict[str, Any]:
    """Compare comparable lesson MCQ scores; the first attempt is a baseline."""
    current = max(0.0, min(100.0, float(current)))
    if previous is None:
        return {"current": round(current, 1), "previous": None, "delta": None, "direction": "baseline"}
    previous = max(0.0, min(100.0, float(previous)))
    delta = round(current - previous, 1)
    return {"current": round(current, 1), "previous": round(previous, 1), "delta": delta,
            "direction": "improved" if delta > 0 else "declined" if delta < 0 else "unchanged"}


def performance_coach(comparison: dict[str, Any], weak_concepts: list[str] | None = None) -> dict[str, str]:
    """Give evidence-grounded praise or firm, non-shaming recovery guidance."""
    direction = comparison.get("direction")
    weak = [str(item) for item in (weak_concepts or [])[:3]]
    current = comparison.get("current")
    previous = comparison.get("previous")
    delta = comparison.get("delta")
    focus = (" Priority gap: " + ", ".join(weak) + ".") if weak else ""
    if direction == "baseline":
        return {"title": "🌱 First checkpoint", "message": f"This is your starting point at {current}%, not a judgement. Build from here.", "next_step": "Review every explanation and try a fresh question set." + focus}
    if direction == "improved":
        return {"title": "🎉 Shabaash! Real progress.", "message": f"Your score moved from {previous}% to {current}% (+{delta} points). The practice is paying off—keep the momentum, but prove the concept in a new scenario.", "next_step": "Attempt a harder transfer problem and explain your reasoning." + focus}
    if direction == "declined":
        return {"title": "💪 Pause, revise, come back stronger.", "message": f"Your score fell from {previous}% to {current}% ({delta} points). Don't rush to the next lesson or ignore the signal. Identify the confusion and fix the gap first. One attempt does not define your ability.", "next_step": "Revisit the missed concepts, solve a targeted exercise, then retry with a fresh sheet." + focus}
    return {"title": "🧭 Stable performance", "message": f"Your score stayed at {current}%. The foundation is holding, but repeating the same level will not stretch your ability.", "next_step": "Solve a changed scenario without looking at the lesson." + focus}
