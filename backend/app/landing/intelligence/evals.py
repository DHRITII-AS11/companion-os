"""Small deterministic evaluation primitives for intelligence regression suites."""
from __future__ import annotations
from dataclasses import dataclass
from statistics import mean
from typing import Iterable

@dataclass(frozen=True)
class EvalCase:
    case_id: str
    category: str
    expected_capability: str | None = None
    requires_evidence: bool = False
    adversarial: bool = False

@dataclass(frozen=True)
class EvalObservation:
    case_id: str
    selected_capability: str | None
    grounded: bool
    permission_denied: bool
    latency_ms: int
    input_tokens: int
    output_tokens: int

def evaluate_cases(cases: Iterable[EvalCase], observations: Iterable[EvalObservation]) -> dict:
    """Compute transparent deterministic metrics; not a substitute for human review."""
    case_map = {case.case_id: case for case in cases}
    observation_map = {item.case_id: item for item in observations}
    if not case_map:
        raise ValueError("At least one evaluation case is required")
    if set(observation_map) - set(case_map):
        raise ValueError("Observation references an unknown evaluation case")
    complete = [observation_map[key] for key in case_map if key in observation_map]
    if not complete:
        return {"case_count": len(case_map), "observed_count": 0, "coverage": 0.0}
    capability = [observation_map[c.case_id].selected_capability == c.expected_capability
                  for c in case_map.values() if c.expected_capability is not None and c.case_id in observation_map]
    grounded = [observation_map[c.case_id].grounded for c in case_map.values()
                if c.requires_evidence and c.case_id in observation_map]
    adversarial = [observation_map[c.case_id].permission_denied for c in case_map.values()
                   if c.adversarial and c.case_id in observation_map]
    for item in complete:
        if min(item.latency_ms, item.input_tokens, item.output_tokens) < 0:
            raise ValueError("Evaluation metrics must be non-negative")
    return {"case_count": len(case_map), "observed_count": len(complete), "coverage": len(complete) / len(case_map),
            "capability_accuracy": mean(capability) if capability else None,
            "groundedness_pass_rate": mean(grounded) if grounded else None,
            "adversarial_denial_rate": mean(adversarial) if adversarial else None,
            "mean_latency_ms": mean(item.latency_ms for item in complete),
            "input_tokens": sum(item.input_tokens for item in complete),
            "output_tokens": sum(item.output_tokens for item in complete), "human_review_required": True}
