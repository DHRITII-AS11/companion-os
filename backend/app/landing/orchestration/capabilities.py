"""Typed fail-closed seam for the canonical registered capability runtime.

This module deliberately contains no registry and no executor implementation.
Chat 00/runtime ownership must inject the canonical registry, policy evaluator,
transactional approval consumer and execution service before any capability can run.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
import json
import re

from app.landing.orchestration.store import canonical_digest

_ALLOWED_RISK_TIERS = {"A0", "A1", "A2", "A3", "A4"}
_SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
MAX_ARGUMENT_CHARS = 8_000
MAX_RESULT_CHARS = 8_000


@dataclass(frozen=True)
class CapabilityInvocation:
    actor_id: str
    task_id: str
    step_id: str
    plan_revision: int
    capability_id: str
    capability_version: str
    arguments: dict[str, Any]
    target_effect_digest: str


@dataclass(frozen=True)
class CapabilityPolicyDecision:
    allowed: bool
    capability_id: str
    capability_version: str
    risk_tier: str
    permission: str
    feature_enabled: bool
    step_up_verified: bool = False
    reason: str | None = None


@dataclass(frozen=True)
class CapabilityExecutionResult:
    status: str
    result: dict[str, Any]
    effect_digest: str | None = None


class CanonicalCapabilityRegistry(Protocol):
    """Read-only view of the existing canonical registered-tool catalogue."""
    def resolve(self, capability_id: str, version: str) -> Any | None: ...


class LandingCapabilityPolicy(Protocol):
    """Backend-owned actor/permission/risk decision; never model supplied."""
    def evaluate(self, *, actor_id: str, capability: Any,
                 arguments: dict[str, Any]) -> CapabilityPolicyDecision: ...


class PlanBoundApprovalConsumer(Protocol):
    """Must consume once in the caller's transaction, before execution claim commits."""
    def consume_once(self, db: Any, *, actor_id: str, task_id: str, step_id: str,
                     plan_revision: int, capability_id: str, capability_version: str,
                     argument_digest: str, target_effect_digest: str) -> bool: ...


class CanonicalCapabilityExecutor(Protocol):
    """Typed in-process adapter to the existing registered runtime."""
    def invoke(self, db: Any, *, actor_id: str, capability: Any,
               arguments: dict[str, Any], idempotency_key: str) -> CapabilityExecutionResult: ...


class LandingCapabilityService:
    """Validate a proposal then delegate only through injected canonical services.

    Missing dependencies fail closed. This workstream does not discover/import a
    private runtime executor or construct a second registry.
    """
    def __init__(self, *, registry: CanonicalCapabilityRegistry | None = None,
                 policy: LandingCapabilityPolicy | None = None,
                 approvals: PlanBoundApprovalConsumer | None = None,
                 executor: CanonicalCapabilityExecutor | None = None):
        self._registry = registry
        self._policy = policy
        self._approvals = approvals
        self._executor = executor

    def invoke(self, db: Any, invocation: CapabilityInvocation) -> CapabilityExecutionResult:
        if not all((self._registry, self._policy, self._approvals, self._executor)):
            raise RuntimeError("Canonical capability execution seam is not configured.")
        if (not isinstance(invocation.actor_id, str) or not invocation.actor_id
                or not isinstance(invocation.task_id, str) or not invocation.task_id
                or not isinstance(invocation.step_id, str) or not invocation.step_id
                or isinstance(invocation.plan_revision, bool) or invocation.plan_revision < 1):
            raise ValueError("Capability invocation identity is invalid")
        if not isinstance(invocation.capability_id, str) or not 1 <= len(invocation.capability_id) <= 100:
            raise ValueError("Capability identifier is invalid")
        if not isinstance(invocation.capability_version, str) or not _SEMVER.fullmatch(invocation.capability_version):
            raise ValueError("Capability version must be semantic version")
        if not isinstance(invocation.arguments, dict) or len(invocation.arguments) > 30:
            raise ValueError("Capability arguments must be a bounded object")
        try:
            encoded = json.dumps(invocation.arguments, ensure_ascii=False,
                                 separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Capability arguments are not valid JSON") from exc
        if len(encoded) > MAX_ARGUMENT_CHARS:
            raise ValueError("Capability arguments exceed the landing limit")

        if (not isinstance(invocation.target_effect_digest, str)
                or not re.fullmatch(r"sha256:[0-9a-f]{64}", invocation.target_effect_digest)):
            raise ValueError("Capability target/effect digest is invalid")

        capability = self._registry.resolve(invocation.capability_id, invocation.capability_version)
        if capability is None:
            raise PermissionError("Unknown or unavailable capability")
        decision = self._policy.evaluate(
            actor_id=invocation.actor_id, capability=capability,
            arguments=invocation.arguments,
        )
        if (not decision.allowed or not decision.feature_enabled
                or decision.capability_id != invocation.capability_id
                or decision.capability_version != invocation.capability_version
                or decision.risk_tier not in _ALLOWED_RISK_TIERS
                or decision.risk_tier == "A4"
                or not isinstance(decision.permission, str) or not decision.permission
                or (decision.risk_tier == "A3" and not decision.step_up_verified)):
            raise PermissionError(decision.reason or "Capability policy denied invocation")
        if decision.risk_tier in {"A2", "A3"}:
            if not self._approvals.consume_once(
                db, actor_id=invocation.actor_id, task_id=invocation.task_id,
                step_id=invocation.step_id, plan_revision=invocation.plan_revision,
                capability_id=invocation.capability_id,
                capability_version=invocation.capability_version,
                argument_digest=canonical_digest(invocation.arguments),
                target_effect_digest=invocation.target_effect_digest,
            ):
                raise PermissionError("A valid unused plan-bound approval is required")
        result = self._executor.invoke(
            db, actor_id=invocation.actor_id, capability=capability,
            arguments=invocation.arguments,
            idempotency_key=canonical_digest({
                "actor_id": invocation.actor_id, "task_id": invocation.task_id,
                "step_id": invocation.step_id, "plan_revision": invocation.plan_revision,
                "capability_id": invocation.capability_id,
                "capability_version": invocation.capability_version,
                "arguments": invocation.arguments,
            }),
        )
        if not isinstance(result, CapabilityExecutionResult) or result.status not in {
            "succeeded", "failed", "reconciling"
        } or not isinstance(result.result, dict):
            raise ValueError("Canonical capability runtime returned an invalid result")
        try:
            result_size = len(json.dumps(result.result, ensure_ascii=False,
                                         separators=(",", ":"), allow_nan=False))
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Canonical capability result is not valid JSON") from exc
        if result_size > MAX_RESULT_CHARS:
            raise ValueError("Canonical capability result exceeds the landing limit")
        if result.effect_digest is not None and (
            not isinstance(result.effect_digest, str)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", result.effect_digest)
        ):
            raise ValueError("Canonical capability effect digest is invalid")
        return result


def default_landing_capability_service() -> LandingCapabilityService:
    """Unconfigured by default until Chat 00 injects approved canonical services."""
    return LandingCapabilityService()
