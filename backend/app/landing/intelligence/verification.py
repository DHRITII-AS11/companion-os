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
    """Only well-formed authoritative, actor- and task-bound records satisfy outcomes."""
    if (not isinstance(actor_id, str) or not actor_id
            or not isinstance(task_id, str) or not task_id
            or not isinstance(required_outcomes, (list, tuple))
            or not 1 <= len(required_outcomes) <= 20
            or any(not isinstance(value, str) or not value or len(value) > 160
                   for value in required_outcomes)
            or len(set(required_outcomes)) != len(required_outcomes)
            or not isinstance(evidence, (list, tuple)) or len(evidence) > 100):
        return VerificationResult("unsupported", False, 0, ("Verification inputs are invalid or incomplete.",))

    valid: list[Evidence] = []
    for item in evidence:
        if (not isinstance(item, Evidence)
                or not isinstance(item.kind, str) or not item.kind or len(item.kind) > 80
                or not isinstance(item.reference, str) or not item.reference or len(item.reference) > 240
                or not isinstance(item.outcome, str) or not item.outcome or len(item.outcome) > 160
                or not isinstance(item.authoritative, bool)
                or not isinstance(item.actor_id, str) or not item.actor_id
                or not isinstance(item.task_id, str) or not item.task_id):
            continue
        if item.authoritative and item.actor_id == actor_id and item.task_id == task_id:
            valid.append(item)

    achieved = {item.outcome for item in valid}
    missing = [outcome for outcome in required_outcomes if outcome not in achieved]
    if not missing:
        return VerificationResult("verified", True, min(len(valid), 8), ())
    if valid:
        return VerificationResult("incomplete", False, min(len(valid), 8),
            ("Required outcomes lack authoritative evidence: " + ", ".join(missing[:8]),))
    return VerificationResult("unsupported", False, 0,
        ("No actor- and task-bound authoritative execution evidence was supplied.",))
