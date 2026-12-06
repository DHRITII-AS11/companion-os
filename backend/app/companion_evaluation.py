"""Deterministic regression metrics for Companion retrieval and intent routing."""
from __future__ import annotations
from typing import Iterable, Sequence


def retrieval_metrics(ranked_ids: Sequence[str], relevant_ids: Iterable[str], k: int = 5) -> dict[str, float]:
    """Return Recall@k, Precision@k, reciprocal rank and hit rate for one query."""
    if k < 1:
        raise ValueError("k must be at least 1")
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("At least one relevant document ID is required")
    ranked = list(ranked_ids[:k])
    hits = [index for index, item in enumerate(ranked, start=1) if item in relevant]
    return {
        "recall_at_k": len(set(ranked) & relevant) / len(relevant),
        "precision_at_k": len(set(ranked) & relevant) / k,
        "reciprocal_rank": 1.0 / min(hits) if hits else 0.0,
        "hit_rate": 1.0 if hits else 0.0,
    }


def aggregate_retrieval_metrics(cases: Sequence[dict], k: int = 5) -> dict[str, float | int]:
    """Macro-average retrieval metrics over cases with expected relevant IDs."""
    if not cases:
        raise ValueError("At least one evaluation case is required")
    results = [retrieval_metrics(case["ranked_ids"], case["relevant_ids"], k) for case in cases]
    keys = ("recall_at_k", "precision_at_k", "reciprocal_rank", "hit_rate")
    return {"case_count": len(results), **{
        key: round(sum(item[key] for item in results) / len(results), 5) for key in keys
    }}
