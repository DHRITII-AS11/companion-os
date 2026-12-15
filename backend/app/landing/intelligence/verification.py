"""Evidence-based task result verification; generated prose is never proof."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Literal, Sequence

VerificationStatus = Literal["verified", "incomplete", "unsupported"]

@dataclass(frozen=True)
class Evidence:
    kind: str
    reference: str
    outcome: str
    authoritative: bool
    actor_id: str
    task_id: str

@dataclass(frozen=True)
class VerificationResult:
    status: VerificationStatus
    verified: bool
    evidence_count: int
    limitations: tuple[str, ...]

def verify_task_outcome(*, actor_id: str, task_id: str, required_outcomes: Sequence[str],
                        evidence: Sequence[Evidence]) -> VerificationResult:
    """Only authoritative, actor- and task-bound records satisfy required outcomes."""
    if not actor_id or not task_id or not required_outcomes:
        return VerificationResult("unsupported", False, 0, ("Verification inputs are incomplete.",))
    valid = [item for item in evidence if isinstance(item, Evidence) and item.authoritative
             and item.actor_id == actor_id and item.task_id == task_id and item.reference and item.outcome]
    achieved = {item.outcome for item in valid}
    missing = [outcome for outcome in required_outcomes if outcome not in achieved]
    if not missing:
        return VerificationResult("verified", True, min(len(valid), 8), ())
    if valid:
        return VerificationResult("incomplete", False, min(len(valid), 8),
            ("Required outcomes lack authoritative evidence: " + ", ".join(missing[:8]),))
    return VerificationResult("unsupported", False, 0,
        ("No actor- and task-bound authoritative execution evidence was supplied.",))
