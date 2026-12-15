"""Trusted server-side usage accounting contracts for Landing intelligence.

Only provider/runtime observations may be recorded. There is intentionally no
HTTP request model for usage: client-reported tokens or quotas are untrusted.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.landing.intelligence.access import ActorContext, IntelligenceLimits


class UsageLimitExceeded(PermissionError):
    pass


class InvalidUsageObservation(ValueError):
    pass


@dataclass(frozen=True)
class UsageObservation:
    actor_id: str
    session_id: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cached_input_tokens: int = 0
    tool_cost_microunits: int = 0
    agent_cost_microunits: int = 0
    source: str = "provider"

    def __post_init__(self) -> None:
        for name in ("actor_id", "session_id", "provider", "model"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value or len(value) > 160:
                raise InvalidUsageObservation(f"{name} is invalid")
        for name in (
            "input_tokens", "output_tokens", "latency_ms", "cached_input_tokens",
            "tool_cost_microunits", "agent_cost_microunits",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise InvalidUsageObservation(f"{name} must be a non-negative integer")
        if self.cached_input_tokens > self.input_tokens:
            raise InvalidUsageObservation("Cached input tokens cannot exceed input tokens")
        if self.source != "provider":
            raise InvalidUsageObservation("Only trusted provider/runtime observations are accepted")


@dataclass(frozen=True)
class SessionUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0
    tool_cost_microunits: int = 0
    agent_cost_microunits: int = 0
    request_count: int = 0


class UsageStore(Protocol):
    def totals_for_session(self, actor_id: str, session_id: str) -> SessionUsage: ...
    def append(self, observation: UsageObservation) -> None: ...


def assert_usage_budget(
    *,
    actor: ActorContext,
    session_id: str,
    estimated_input_tokens: int,
    reserved_output_tokens: int,
    limits: IntelligenceLimits,
    store: UsageStore,
) -> None:
    """Preflight server-estimated usage before provider invocation."""
    if actor.kind in {"anonymous_visitor", "guest_trial_user"}:
        raise UsageLimitExceeded("This actor class has no enabled model budget")
    if not actor.principal_id or not isinstance(session_id, str) or not session_id:
        raise UsageLimitExceeded("Authenticated session context is required")
    if type(estimated_input_tokens) is not int or estimated_input_tokens < 0:
        raise UsageLimitExceeded("Invalid server-estimated input token count")
    if type(reserved_output_tokens) is not int or reserved_output_tokens < 1:
        raise UsageLimitExceeded("Invalid output token reservation")
    if estimated_input_tokens > limits.input_tokens_per_request:
        raise UsageLimitExceeded("Input token request exceeds policy")
    if reserved_output_tokens > limits.output_tokens_per_request:
        raise UsageLimitExceeded("Output token reservation exceeds policy")
    totals = store.totals_for_session(actor.principal_id, session_id)
    if totals.request_count >= limits.requests_per_session:
        raise UsageLimitExceeded("Session request budget exhausted")


def record_provider_usage(
    *,
    actor: ActorContext,
    observation: UsageObservation,
    store: UsageStore,
) -> None:
    """Persist a provider-originated usage record under the resolved principal."""
    if actor.kind in {"anonymous_visitor", "guest_trial_user"} or not actor.principal_id:
        raise UsageLimitExceeded("Usage cannot be recorded for an untrusted guest context")
    if observation.actor_id != actor.principal_id:
        raise InvalidUsageObservation("Usage actor does not match authenticated principal")
    store.append(observation)
