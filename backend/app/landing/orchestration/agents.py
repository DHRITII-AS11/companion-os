"""Bounded, policy-gated multi-agent orchestration primitives for WS-03 Phase 4.

The coordinator accepts only trusted agent descriptors and an injected runner.
It does not create a tool registry or execute capabilities itself. The runner
must use the canonical capability seam and enforce the descriptor's tool grants.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Protocol
import json
import re

from app.landing.orchestration.store import canonical_digest
from app.landing.intelligence.verification import Evidence, verify_task_outcome

_ALLOWED_RISK = {"A0", "A1", "A2", "A3", "A4"}
_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,99}$")
MAX_AGENT_STEPS = 20
MAX_AGENT_INPUT_CHARS = 8_000
MAX_AGENT_OUTPUT_CHARS = 12_000
MAX_SHARED_STATE_CHARS = 12_000


@dataclass(frozen=True)
class AgentDescriptor:
    """Trusted server-side agent identity and execution envelope."""
    agent_id: str
    version: str
    purpose: str
    risk_tier: str = "A0"
    tool_permissions: tuple[str, ...] = ()
    memory_scope: str = "task"
    max_attempts: int = 2
    timeout_seconds: int = 30


@dataclass(frozen=True)
class AgentPlanStep:
    step_id: str
    agent_id: str
    agent_version: str
    input: dict[str, Any]
    depends_on: tuple[str, ...] = ()
    risk_tier: str = "A0"


@dataclass(frozen=True)
class AgentAuthorization:
    allowed: bool
    step_up_verified: bool = False
    reason_code: str = "POLICY_DENIED"


@dataclass(frozen=True)
class AgentRunResult:
    status: str
    output: dict[str, Any] = field(default_factory=dict)
    verified: bool = False
    retryable: bool = False
    error_code: str | None = None
    evidence: tuple[Evidence, ...] = ()


class AgentCatalog(Protocol):
    def resolve(self, agent_id: str, version: str) -> AgentDescriptor | None: ...


class AgentPolicy(Protocol):
    def authorize(self, *, actor_id: str, agent: AgentDescriptor,
                  input: dict[str, Any]) -> AgentAuthorization: ...


class AgentApprovalGate(Protocol):
    def consume_once(self, *, actor_id: str, task_id: str, step_id: str,
                     plan_revision: int, agent_id: str, agent_version: str,
                     input_digest: str) -> bool: ...


class AgentRunner(Protocol):
    def run(self, *, actor_id: str, task_id: str, step_id: str,
            agent: AgentDescriptor, input: dict[str, Any],
            dependency_outputs: dict[str, dict[str, Any]],
            shared_state: dict[str, Any], idempotency_key: str,
            timeout_seconds: int) -> AgentRunResult: ...


def _bounded_json(value: Any, limit: int, label: str) -> str:
    try:
        encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} must be valid JSON") from exc
    if len(encoded) > limit:
        raise ValueError(f"{label} exceeds its size limit")
    return encoded


def _validate_plan(steps: list[AgentPlanStep]) -> tuple[dict[str, AgentPlanStep], list[str]]:
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_AGENT_STEPS:
        raise ValueError("Agent plan must contain between 1 and 20 steps")
    by_id: dict[str, AgentPlanStep] = {}
    for step in steps:
        if not isinstance(step, AgentPlanStep):
            raise ValueError("Agent plan contains an invalid step")
        if (not isinstance(step.step_id, str) or not _ID.fullmatch(step.step_id)
                or not isinstance(step.agent_id, str) or not _ID.fullmatch(step.agent_id)
                or not isinstance(step.agent_version, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", step.agent_version)
                or not isinstance(step.input, dict) or not isinstance(step.depends_on, tuple)
                or not isinstance(step.risk_tier, str) or step.risk_tier not in _ALLOWED_RISK):
            raise ValueError("Agent step identity, input, dependencies, or risk tier is invalid")
        _bounded_json(step.input, MAX_AGENT_INPUT_CHARS, "Agent input")
        if (any(not isinstance(item, str) or not _ID.fullmatch(item) for item in step.depends_on)
                or len(set(step.depends_on)) != len(step.depends_on) or step.step_id in step.depends_on):
            raise ValueError("Agent dependencies contain duplicates or a self-reference")
        if step.step_id in by_id:
            raise ValueError("Agent plan contains duplicate step IDs")
        by_id[step.step_id] = step

    for step in steps:
        if any(dependency not in by_id for dependency in step.depends_on):
            raise ValueError("Agent plan references an unknown dependency")

    # Stable Kahn topological sort; the supplied order breaks ties deterministically.
    remaining = {step.step_id: set(step.depends_on) for step in steps}
    order: list[str] = []
    while remaining:
        ready = [step.step_id for step in steps
                 if step.step_id in remaining and not remaining[step.step_id]]
        if not ready:
            raise ValueError("Agent plan contains a dependency cycle")
        for step_id in ready:
            order.append(step_id)
            remaining.pop(step_id)
            for dependencies in remaining.values():
                dependencies.discard(step_id)
    return by_id, order


class AgentOrchestrator:
    """Execute a bounded DAG with policy, approval, retry and checkpoint gates.

    A checkpoint callback is mandatory: callers must persist each snapshot before
    advancing to another wave. Production wiring should persist it with the task
    row's compare-and-swap version; this module intentionally does not own DB
    transactions or the application composition root.
    """

    def __init__(self, *, catalog: AgentCatalog, policy: AgentPolicy,
                 approvals: AgentApprovalGate, runner: AgentRunner,
                 max_parallelism: int = 3):
        if isinstance(max_parallelism, bool) or not isinstance(max_parallelism, int) or not 1 <= max_parallelism <= 4:
            raise ValueError("Agent parallelism must be between 1 and 4")
        self.catalog = catalog
        self.policy = policy
        self.approvals = approvals
        self.runner = runner
        self.max_parallelism = max_parallelism

    def execute(self, *, actor_id: str, task_id: str, plan_revision: int,
                steps: list[AgentPlanStep], checkpoint: Callable[[dict[str, Any]], None],
                is_cancelled: Callable[[], bool] = lambda: False) -> dict[str, Any]:
        if (not isinstance(actor_id, str) or not actor_id or not isinstance(task_id, str) or not task_id
                or isinstance(plan_revision, bool) or not isinstance(plan_revision, int) or plan_revision < 1
                or not callable(checkpoint) or not callable(is_cancelled)):
            raise ValueError("Agent execution identity or checkpoint is invalid")
        by_id, order = _validate_plan(steps)
        descriptors: dict[str, AgentDescriptor] = {}
        for step_id in order:
            step = by_id[step_id]
            descriptor = self.catalog.resolve(step.agent_id, step.agent_version)
            if (not isinstance(descriptor, AgentDescriptor)
                    or descriptor.agent_id != step.agent_id
                    or descriptor.version != step.agent_version
                    or not isinstance(descriptor.purpose, str) or not descriptor.purpose
                    or not isinstance(descriptor.risk_tier, str)
                    or descriptor.risk_tier not in _ALLOWED_RISK
                    or step.risk_tier != descriptor.risk_tier
                    or not isinstance(descriptor.tool_permissions, tuple)
                    or len(descriptor.tool_permissions) > 30
                    or any(not isinstance(item, str) or not item or len(item) > 100
                           for item in descriptor.tool_permissions)
                    or descriptor.memory_scope not in {"none", "task", "conversation"}
                    or isinstance(descriptor.max_attempts, bool)
                    or not isinstance(descriptor.max_attempts, int) or not 1 <= descriptor.max_attempts <= 3
                    or isinstance(descriptor.timeout_seconds, bool)
                    or not isinstance(descriptor.timeout_seconds, int) or not 1 <= descriptor.timeout_seconds <= 120):
                raise ValueError("Agent catalog returned an invalid or unavailable descriptor")
            descriptors[step_id] = descriptor

        state: dict[str, Any] = {}
        outputs: dict[str, dict[str, Any]] = {}
        statuses: dict[str, str] = {step_id: "pending" for step_id in order}
        errors: dict[str, str] = {}
        conflicts: dict[str, list[str]] = {}
        attempts: dict[str, int] = {step_id: 0 for step_id in order}
        snapshot = {
            "task_id": task_id, "plan_revision": plan_revision, "status": "planning",
            "step_statuses": dict(statuses), "attempts": dict(attempts),
            "outputs": {}, "shared_state": {}, "conflicts": {},
        }
        checkpoint(snapshot)

        def run_one(step_id: str, state_snapshot: dict[str, Any],
                    dependency_outputs: dict[str, dict[str, Any]]) -> tuple[str, str, dict[str, Any] | None, int, str | None]:
            step = by_id[step_id]
            descriptor = descriptors[step_id]
            if is_cancelled():
                return step_id, "cancelled", None, 0, "CANCELLED"
            decision = self.policy.authorize(actor_id=actor_id, agent=descriptor, input=step.input)
            if (not isinstance(decision, AgentAuthorization)
                    or not isinstance(decision.allowed, bool)
                    or not isinstance(decision.step_up_verified, bool)
                    or not decision.allowed):
                return step_id, "blocked", None, 0, getattr(decision, "reason_code", "POLICY_DENIED")
            if step.risk_tier == "A4":
                return step_id, "blocked", None, 0, "RISK_TIER_DENIED"
            if step.risk_tier == "A3" and not decision.step_up_verified:
                return step_id, "blocked", None, 0, "STEP_UP_REQUIRED"
            if step.risk_tier in {"A2", "A3"}:
                approved = self.approvals.consume_once(
                    actor_id=actor_id, task_id=task_id, step_id=step.step_id,
                    plan_revision=plan_revision, agent_id=step.agent_id,
                    agent_version=step.agent_version, input_digest=canonical_digest(step.input),
                )
                if not approved:
                    return step_id, "awaiting_approval", None, 0, "APPROVAL_REQUIRED"
            key = canonical_digest({
                "actor_id": actor_id, "task_id": task_id, "step_id": step.step_id,
                "plan_revision": plan_revision, "agent_id": step.agent_id,
                "agent_version": step.agent_version, "input": step.input,
            })
            last_error = "AGENT_FAILED"
            for attempt in range(1, descriptor.max_attempts + 1):
                if is_cancelled():
                    return step_id, "cancelled", None, attempt - 1, "CANCELLED"
                try:
                    result = self.runner.run(
                        actor_id=actor_id, task_id=task_id, step_id=step_id,
                        agent=descriptor, input=step.input,
                        dependency_outputs=dependency_outputs,
                        shared_state=state_snapshot, idempotency_key=key,
                        timeout_seconds=descriptor.timeout_seconds,
                    )
                except Exception:
                    # Unknown side-effect outcome is never blindly retried.
                    return step_id, "failed", None, attempt, "AGENT_RUNTIME_ERROR"
                if (not isinstance(result, AgentRunResult) or not isinstance(result.status, str)
                        or result.status not in {"succeeded", "failed"}
                        or not isinstance(result.output, dict)
                        or not isinstance(result.verified, bool)
                        or not isinstance(result.retryable, bool)
                        or not isinstance(result.evidence, tuple)
                        or len(result.evidence) > 100):
                    return step_id, "failed", None, attempt, "INVALID_AGENT_RESULT"
                try:
                    _bounded_json(result.output, MAX_AGENT_OUTPUT_CHARS, "Agent output")
                except ValueError:
                    return step_id, "failed", None, attempt, "INVALID_AGENT_OUTPUT"
                if result.status == "succeeded":
                    verification = verify_task_outcome(
                        actor_id=actor_id,
                        task_id=task_id,
                        required_outcomes=[f"agent_step:{step_id}"],
                        evidence=result.evidence,
                    )
                    if not verification.verified:
                        return step_id, "unverified", None, attempt, "AUTHORITATIVE_EVIDENCE_REQUIRED"
                    return step_id, "completed", result.output, attempt, None
                last_error = result.error_code if isinstance(result.error_code, str) and result.error_code else "AGENT_FAILED"
                if not result.retryable or attempt == descriptor.max_attempts:
                    break
            return step_id, "failed", None, attempt, last_error

        with ThreadPoolExecutor(max_workers=self.max_parallelism) as pool:
            while any(value == "pending" for value in statuses.values()):
                if is_cancelled():
                    for step_id, status in statuses.items():
                        if status == "pending":
                            statuses[step_id] = "cancelled"
                            errors[step_id] = "CANCELLED"
                    break

                progressed = False
                for step_id in order:
                    if statuses[step_id] != "pending":
                        continue
                    dependencies = by_id[step_id].depends_on
                    if any(statuses[item] in {"failed", "blocked", "awaiting_approval", "skipped", "cancelled", "unverified"} for item in dependencies):
                        statuses[step_id] = "skipped"
                        errors[step_id] = "DEPENDENCY_NOT_COMPLETED"
                        progressed = True
                ready = [
                    step_id for step_id in order
                    if statuses[step_id] == "pending"
                    and all(statuses[item] == "completed" for item in by_id[step_id].depends_on)
                ]
                if ready:
                    progressed = True
                    state_snapshot = dict(state)
                    dependency_snapshots = {
                        step_id: {dependency: outputs[dependency] for dependency in by_id[step_id].depends_on}
                        for step_id in ready
                    }
                    futures = {
                        pool.submit(run_one, step_id, state_snapshot, dependency_snapshots[step_id]): step_id
                        for step_id in ready[:self.max_parallelism]
                    }
                    for future, step_id in futures.items():
                        returned_id, status, output, attempt_count, error = future.result()
                        statuses[returned_id] = status
                        attempts[returned_id] = attempt_count
                        if output is not None:
                            outputs[returned_id] = output
                            patch = output.get("state_patch", {})
                            if patch:
                                if not isinstance(patch, dict):
                                    statuses[returned_id] = "failed"
                                    outputs.pop(returned_id, None)
                                    errors[returned_id] = "INVALID_STATE_PATCH"
                                else:
                                    for key, value in patch.items():
                                        if key in state and state[key] != value:
                                            conflicts.setdefault(key, []).append(returned_id)
                                            state.pop(key, None)
                                        elif key not in conflicts:
                                            state[key] = value
                        if error:
                            errors[returned_id] = error
                if not progressed:
                    raise RuntimeError("Agent scheduler reached an invalid non-terminal state")

                _bounded_json(state, MAX_SHARED_STATE_CHARS, "Agent shared state")
                snapshot = {
                    "task_id": task_id, "plan_revision": plan_revision,
                    "status": "executing", "step_statuses": dict(statuses),
                    "attempts": dict(attempts), "outputs": dict(outputs),
                    "shared_state": dict(state), "conflicts": dict(conflicts),
                    "errors": dict(errors),
                }
                # Persistence failure stops subsequent agent work.
                checkpoint(snapshot)

        if is_cancelled() and any(value == "cancelled" for value in statuses.values()):
            overall = "cancelled"
        elif any(value in {"failed", "blocked", "awaiting_approval", "skipped", "unverified"} for value in statuses.values()) or conflicts:
            overall = "partially_completed" if any(value == "completed" for value in statuses.values()) else "failed"
        else:
            overall = "completed"
        final = {
            "task_id": task_id, "plan_revision": plan_revision, "status": overall,
            "step_statuses": dict(statuses), "attempts": dict(attempts),
            "outputs": dict(outputs), "shared_state": dict(state),
            "conflicts": dict(conflicts), "errors": dict(errors),
        }
        checkpoint(final)
        return final
