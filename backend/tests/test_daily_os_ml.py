from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import ActivityEvent, Resource

client = TestClient(app)


def test_model_training_requires_sufficient_scored_evidence():
    response = client.post("/api/v1/daily-os/model/train")
    assert response.status_code == 409
    assert "20" in response.json()["detail"]


def test_model_training_uses_chronological_holdout_and_erasure_removes_model():
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        for index in range(30):
            passed = index % 2 == 0
            db.add(ActivityEvent(
                owner_id="local", source="engineering_arena", activity_type="coding_problem",
                action=f"assessment-{index}", outcome="passed" if passed else "failed",
                skill_tags=["python", "algorithms"] if passed else ["python"],
                score=85 if passed else 42, difficulty="intermediate",
                occurred_at=now - timedelta(days=30-index), recorded_at=now,
                idempotency_key=f"ml-test-{index}",
            ))
        db.commit()

    trained = client.post("/api/v1/daily-os/model/train")
    assert trained.status_code == 200, trained.text
    result = trained.json()
    assert result["algorithm"] == "l2_logistic_regression"
    assert result["training"]["sample_count"] == 24
    assert result["training"]["holdout_count"] == 6
    assert result["metrics"]["sample_count"] == 6
    assert 0 <= result["metrics"]["accuracy"] <= 1
    assert result["lineage"]["raw_content_used"] is False

    prediction = client.post("/api/v1/daily-os/model/predict", json={
        "skill_tags": ["python"], "source": "engineering_arena", "difficulty": "intermediate",
    })
    assert prediction.status_code == 200
    assert 0 <= prediction.json()["predicted_pass_probability"] <= 1
    assert prediction.json()["confidence"] == "low"

    evaluation = client.get("/api/v1/daily-os/model/evaluation")
    assert evaluation.status_code == 200
    assert evaluation.json()["trained"] is True

    erased = client.delete("/api/v1/daily-os/activity")
    assert erased.status_code == 200
    assert erased.json()["trained_models_deleted"] == 1
    assert client.get("/api/v1/daily-os/model/evaluation").json()["trained"] is False
    with SessionLocal() as db:
        assert db.scalars(select(Resource).where(Resource.resource_type == "daily_os_model")).all() == []


def test_model_training_is_blocked_without_explicit_consent():
    disabled = client.put("/api/v1/daily-os/consent", json={
        "analytics_enabled": False, "retention_days": 365, "policy_version": "test",
    })
    assert disabled.status_code == 200
    trained = client.post("/api/v1/daily-os/model/train")
    assert trained.status_code == 403
