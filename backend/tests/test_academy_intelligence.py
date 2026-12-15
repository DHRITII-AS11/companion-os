from datetime import datetime, timedelta, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.academy import seed_academy
from app.academy_intelligence import build_profile
from app.db import Base
from app.models import Resource


def _session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False)()


def test_skill_intelligence_does_not_treat_lesson_completion_as_mastery():
    db = _session()
    try:
        seed_academy(db)
        skill = db.query(Resource).filter_by(resource_type="skill", title="Frontend Foundations").first()
        skill.payload = {**skill.payload, "stages": {"understand": True, "visualize": True, "explore": True, "investigate": True, "solve": True}}
        db.commit()
        profile = build_profile(db)
        item = next(row for row in profile["skills"] if row["skill_id"] == skill.id)
        assert item["stage_progress_percent"] == 71
        assert item["competency_score"] is None
        assert item["confidence"] == "insufficient-evidence"
        assert any(signal["skill_id"] == skill.id for signal in profile["weakness_signals"])
    finally:
        db.close()


def test_skill_intelligence_uses_hidden_test_and_reviewed_project_evidence():
    db = _session()
    try:
        seed_academy(db)
        skill = db.query(Resource).filter_by(resource_type="skill", title="Frontend Foundations").first()
        db.add(Resource(owner_id="local", resource_type="engineering_attempt", title="Autocomplete accepted", status="accepted", payload={
            "problem_id": skill.payload["assessment_problem_id"], "result": {"score": 100, "functional_score": 100},
            "created_at": datetime.now(timezone.utc).isoformat(),
        }))
        skill.payload = {**skill.payload, "submission": {"review_status": "approved", "score": 4.5, "reviewed_at": datetime.now(timezone.utc).isoformat()}}
        db.commit()
        profile = build_profile(db)
        item = next(row for row in profile["skills"] if row["skill_id"] == skill.id)
        assert item["competency_score"] == 96
        assert item["confidence"] == "high"
        assert set(item["evidence"]) == {"hidden-test challenge", "reviewed practical project"}
    finally:
        db.close()


def test_skill_retention_refreshers_are_non_punitive():
    db = _session()
    try:
        seed_academy(db)
        skill = db.query(Resource).filter_by(resource_type="skill", title="Frontend Foundations").first()
        old = (datetime.now(timezone.utc) - timedelta(days=45)).isoformat()
        db.add(Resource(owner_id="local", resource_type="engineering_attempt", title="Old accepted challenge", status="accepted", payload={
            "problem_id": skill.payload["assessment_problem_id"], "result": {"score": 100, "functional_score": 100}, "created_at": old,
        }))
        db.commit()
        profile = build_profile(db, refresh_after_days=30)
        refresher = next(row for row in profile["retention_refreshers"] if row["skill_id"] == skill.id)
        assert refresher["days_since_verification"] >= 44
        assert "XP is never removed" in refresher["reason"]
    finally:
        db.close()


def test_adaptive_recommendations_prioritize_failed_evidence_with_explanation():
    db = _session()
    try:
        seed_academy(db)
        skills = db.query(Resource).filter_by(resource_type="skill").all()
        target = next(skill for skill in skills if skill.payload.get("assessment_problem_id"))
        untouched = next(skill for skill in skills if skill.id != target.id)
        db.add(Resource(
            owner_id="local",
            resource_type="engineering_attempt",
            title="Latest failed challenge",
            status="rejected",
            payload={
                "problem_id": target.payload["assessment_problem_id"],
                "result": {"functional_score": 35},
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        ))
        db.commit()
        profile = build_profile(db)
        actions = profile["recommended_next_actions"]
        assert actions[0]["skill_id"] == target.id
        assert actions[0]["priority_score"] == 100
        assert "did not pass" in actions[0]["reason"]
        untouched_item = next(item for item in profile["skills"] if item["skill_id"] == untouched.id)
        assert untouched_item["next_stage"] == "understand"
        assert untouched_item["priority_score"] < actions[0]["priority_score"]
    finally:
        db.close()


def test_malformed_assessment_and_project_scores_are_not_treated_as_mastery():
    db = _session()
    try:
        seed_academy(db)
        skill = db.query(Resource).filter_by(resource_type="skill", title="Frontend Foundations").first()
        skill.payload = {
            **skill.payload,
            "assessment": {"verified": True, "functional_score": "NaN"},
            "submission": {"review_status": "approved", "score": "not-a-number"},
        }
        db.commit()
        profile = build_profile(db)
        item = next(row for row in profile["skills"] if row["skill_id"] == skill.id)
        assert item["competency_score"] is None
        assert item["confidence"] == "insufficient-evidence"
        assert item["evidence"] == []
    finally:
        db.close()



def test_assessment_comparison_uses_baseline_and_directional_deltas():
    from app.academy_intelligence import compare_assessment_performance, performance_coach

    baseline = compare_assessment_performance(62, None)
    assert baseline == {"current": 62.0, "previous": None, "delta": None, "direction": "baseline"}
    assert "starting point" in performance_coach(baseline)["message"]

    improved = compare_assessment_performance(81, 62)
    assert improved["delta"] == 19
    assert improved["direction"] == "improved"
    assert "Shabaash" in performance_coach(improved)["title"]

    declined = compare_assessment_performance(45, 62)
    assert declined["delta"] == -17
    assert declined["direction"] == "declined"
    assert "fresh sheet" in performance_coach(declined)["next_step"]

    unchanged = compare_assessment_performance(62, 62)
    assert unchanged["direction"] == "unchanged"


def test_assessment_comparison_clamps_scores_to_valid_range():
    from app.academy_intelligence import compare_assessment_performance

    result = compare_assessment_performance(120, -5)
    assert result["current"] == 100
    assert result["previous"] == 0
    assert result["delta"] == 100
