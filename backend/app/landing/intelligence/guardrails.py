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
    if (isinstance(max_items, bool) or not isinstance(max_items, int) or not 1 <= max_items <= 100
            or isinstance(max_chars_each, bool) or not isinstance(max_chars_each, int) or not 1 <= max_chars_each <= 100_000
            or isinstance(max_total_chars, bool) or not isinstance(max_total_chars, int)
            or not 1 <= max_total_chars <= 1_000_000):
        raise GuardrailViolation("Context budget configuration is invalid")
    try:
        items = list(contexts)
    except (TypeError, ValueError) as exc:
        raise GuardrailViolation("Context collection is invalid") from exc
    if len(items) > max_items:
        raise GuardrailViolation("Untrusted context item limit exceeded")
    total, accepted, seen = 0, [], set()
    for item in items:
        if not isinstance(item, UntrustedContext):
            raise GuardrailViolation("Context item has an invalid type")
        if not isinstance(item.source_kind, str) or item.source_kind not in UNTRUSTED_SOURCE_KINDS:
            raise GuardrailViolation("Unknown context trust classification")
        if not isinstance(item.source_ref, str) or not item.source_ref or len(item.source_ref) > 240:
            raise GuardrailViolation("Context source reference is invalid")
        if not isinstance(item.content, str) or len(item.content) > max_chars_each:
            raise GuardrailViolation("Context content is invalid or oversized")
        if item.source_ref in seen:
            continue
        total += len(item.content)
        if total > max_total_chars:
            raise GuardrailViolation("Total untrusted context budget exceeded")
        seen.add(item.source_ref)
        accepted.append(item)
    return tuple(accepted)


def require_actor_scope(*, requested_actor_id: str, resolved_actor_id: str, resource_actor_id: str) -> None:
    """Reject cross-principal access before a resource payload is consumed."""
    if (not all(isinstance(value, str) and value for value in
                (requested_actor_id, resolved_actor_id, resource_actor_id))
            or requested_actor_id != resolved_actor_id
            or requested_actor_id != resource_actor_id):
        raise PermissionError("Resource is not available to this actor")
