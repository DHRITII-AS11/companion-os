"""Consent-gated, per-principal ML training and evaluation for Daily OS.

This small logistic-regression baseline learns assessment pass probability from
skill, source and difficulty metadata. It never trains on lesson text, code,
chat transcripts or user-authored content.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import math

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import ActivityEvent, Resource
from app.security import require_local_access
from app.daily_os_intelligence import activity_collection_enabled

router = APIRouter(prefix="/api/v1/daily-os/model", tags=["Daily OS ML"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sigmoid(value: float) -> float:
    value = max(-30.0, min(30.0, value))
    return 1.0 / (1.0 + math.exp(-value))


def _features(row: ActivityEvent, vocabulary: list[str]) -> list[float]:
    active = {
        *(f"skill:{tag}" for tag in (row.skill_tags or [])),
        f"difficulty:{row.difficulty or 'unknown'}",
        f"source:{row.source or 'unknown'}",
    }
    return [1.0, *[1.0 if name in active else 0.0 for name in vocabulary]]


def _predict(vector: list[float], coefficients: list[float]) -> float:
    return _sigmoid(sum(x * w for x, w in zip(vector, coefficients)))


def _fit(rows: list[ActivityEvent], vocabulary: list[str]) -> list[float]:
    width = len(vocabulary) + 1
    weights = [0.0] * width
    examples = [(_features(row, vocabulary), 1.0 if row.outcome == "passed" else 0.0) for row in rows]
    rate, regularization = 0.12, 0.02
    for step in range(600):
        gradients = [0.0] * width
        for vector, label in examples:
            error = _predict(vector, weights) - label
            for index, value in enumerate(vector):
                gradients[index] += error * value
        scale = 1.0 / max(1, len(examples))
        for index in range(width):
            penalty = 0.0 if index == 0 else regularization * weights[index]
            weights[index] -= rate * (gradients[index] * scale + penalty)
        if step in {199, 399}:
            rate *= 0.7
    return weights


def _metrics(rows: list[ActivityEvent], vocabulary: list[str], weights: list[float]) -> dict:
    tp = tn = fp = fn = 0
    brier = 0.0
    for row in rows:
        probability = _predict(_features(row, vocabulary), weights)
        actual = row.outcome == "passed"
        predicted = probability >= 0.5
        tp += int(predicted and actual)
        tn += int(not predicted and not actual)
        fp += int(predicted and not actual)
        fn += int(not predicted and actual)
        brier += (probability - float(actual)) ** 2
    total = max(1, len(rows))
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    return {
        "sample_count": len(rows),
        "accuracy": round((tp + tn) / total, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(2 * precision * recall / max(1e-12, precision + recall), 4),
        "brier_score": round(brier / total, 4),
        "positive_count": tp + fn,
        "negative_count": tn + fp,
    }


def _model_row(db: Session, owner_id: str) -> Resource | None:
    return db.scalar(select(Resource).where(
        Resource.resource_type == "daily_os_model",
        Resource.owner_id == owner_id,
    ).order_by(Resource.updated_at.desc(), Resource.id.desc()))


@router.post("/train")
def train_model(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    if not activity_collection_enabled(db, owner_id):
        raise HTTPException(403, "Explicit analytics consent is required before model training.")
    rows = db.scalars(select(ActivityEvent).where(
        ActivityEvent.owner_id == owner_id,
        ActivityEvent.score.is_not(None),
        ActivityEvent.outcome.in_(["passed", "failed"]),
    ).order_by(ActivityEvent.occurred_at.asc(), ActivityEvent.id.asc())).all()
    rows = [row for row in rows if row.skill_tags]
    if len(rows) < 20:
        raise HTTPException(409, f"At least 20 scored, skill-tagged pass/fail assessments are required; found {len(rows)}.")
    split = max(4, int(len(rows) * 0.2))
    split = min(split, len(rows) - 8)
    training, testing = rows[:-split], rows[-split:]
    train_labels = {row.outcome for row in training}
    test_labels = {row.outcome for row in testing}
    if train_labels != {"passed", "failed"} or test_labels != {"passed", "failed"}:
        raise HTTPException(409, "Chronological training and holdout windows must each contain both passed and failed outcomes.")
    vocabulary = sorted({
        *(f"skill:{tag}" for row in training for tag in (row.skill_tags or [])),
        *(f"difficulty:{row.difficulty or 'unknown'}" for row in training),
        *(f"source:{row.source or 'unknown'}" for row in training),
    })
    coefficients = _fit(training, vocabulary)
    metrics = _metrics(testing, vocabulary, coefficients)
    fingerprint_input = "|".join(f"{row.id}:{row.occurred_at.isoformat()}:{row.outcome}" for row in rows)
    payload = {
        "algorithm": "l2_logistic_regression",
        "version": 1,
        "feature_names": vocabulary,
        "coefficients": [round(value, 8) for value in coefficients],
        "metrics": metrics,
        "training": {
            "sample_count": len(training),
            "holdout_count": len(testing),
            "training_window_start": training[0].occurred_at.isoformat(),
            "training_window_end": training[-1].occurred_at.isoformat(),
            "holdout_window_start": testing[0].occurred_at.isoformat(),
            "holdout_window_end": testing[-1].occurred_at.isoformat(),
        },
        "lineage": {
            "event_ids": [row.id for row in rows],
            "fingerprint": hashlib.sha256(fingerprint_input.encode()).hexdigest(),
            "consent_required": True,
            "raw_content_used": False,
        },
        "trained_at": _now(),
        "limitations": "Per-principal baseline model; chronological holdout metrics are descriptive, not a guarantee of future learning outcomes or calibrated mastery.",
    }
    existing = _model_row(db, owner_id)
    if existing:
        existing.payload = payload
        existing.title = "Daily OS assessment outcome model"
        existing.status = "trained"
        row = existing
    else:
        row = Resource(owner_id=owner_id, resource_type="daily_os_model",
                       title="Daily OS assessment outcome model", status="trained", payload=payload)
        db.add(row)
    db.commit()
    db.refresh(row)
    return {"model_id": row.id, **payload}


class PredictionInput(BaseModel):
    skill_tags: list[str] = Field(default_factory=list, max_length=20)
    source: str = Field(default="engineering_arena", min_length=1, max_length=48)
    difficulty: str = Field(default="unknown", min_length=1, max_length=24)


@router.post("/predict")
def predict_outcome(body: PredictionInput, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    owner_id = principal["user_id"]
    if not activity_collection_enabled(db, owner_id):
        raise HTTPException(403, "Explicit analytics consent is required before using the learned model.")
    row = _model_row(db, owner_id)
    if row is None:
        raise HTTPException(404, "No trained Daily OS model exists for this learner.")
    class FeatureRow:
        skill_tags = body.skill_tags
        difficulty = body.difficulty
        source = body.source
    probability = _predict(_features(FeatureRow(), row.payload["feature_names"]), row.payload["coefficients"])
    return {
        "predicted_pass_probability": round(probability, 4),
        "confidence": "low",
        "model_id": row.id,
        "interpretation": "Experimental baseline prediction from historical assessment metadata; do not use as a mastery or certification decision.",
    }


@router.get("/evaluation")
def model_evaluation(db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _model_row(db, principal["user_id"])
    if row is None:
        return {"trained": False, "reason": "No model has been trained for this learner."}
    return {
        "trained": True, "model_id": row.id, "algorithm": row.payload.get("algorithm"),
        "trained_at": row.payload.get("trained_at"),
        "training": row.payload.get("training"), "metrics": row.payload.get("metrics"),
        "lineage": row.payload.get("lineage"),
        "limitations": row.payload.get("limitations"),
    }
