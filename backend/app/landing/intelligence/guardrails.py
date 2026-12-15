"""Deterministic guardrails for untrusted model, user, retrieval and tool data."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Iterable

UNTRUSTED_SOURCE_KINDS = frozenset({"user", "retrieved_document", "web_content", "tool_output", "model_output"})

@dataclass(frozen=True)
class UntrustedContext:
    source_kind: str
    source_ref: str
    content: str

class GuardrailViolation(ValueError):
    pass

def build_untrusted_context(contexts: Iterable[UntrustedContext], *, max_items: int = 12,
                            max_chars_each: int = 6000, max_total_chars: int = 24000) -> tuple[UntrustedContext, ...]:
    """Validate and bound evidence; content never becomes policy or authorization."""
    items = list(contexts)
    if len(items) > max_items:
        raise GuardrailViolation("Untrusted context item limit exceeded")
    total, accepted, seen = 0, [], set()
    for item in items:
        if not isinstance(item, UntrustedContext):
            raise GuardrailViolation("Context item has an invalid type")
        if item.source_kind not in UNTRUSTED_SOURCE_KINDS:
            raise GuardrailViolation("Unknown context trust classification")
        if not item.source_ref or len(item.source_ref) > 240:
            raise GuardrailViolation("Context source reference is invalid")
        if item.source_ref in seen:
            continue
        if not isinstance(item.content, str) or len(item.content) > max_chars_each:
            raise GuardrailViolation("Context content is invalid or oversized")
        total += len(item.content)
        if total > max_total_chars:
            raise GuardrailViolation("Total untrusted context budget exceeded")
        seen.add(item.source_ref)
        accepted.append(item)
    return tuple(accepted)

def require_actor_scope(*, requested_actor_id: str, resolved_actor_id: str, resource_actor_id: str) -> None:
    """Reject cross-principal access before a resource payload is consumed."""
    if not requested_actor_id or requested_actor_id != resolved_actor_id or requested_actor_id != resource_actor_id:
        raise PermissionError("Resource is not available to this actor")
