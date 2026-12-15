"""Tests for the typed fail-closed canonical capability seam."""
import pytest

from app.landing.orchestration.capabilities import (
    CapabilityExecutionResult,
    CapabilityInvocation,
    CapabilityPolicyDecision,
    LandingCapabilityService,
)


def invocation(**overrides):
    values = {
        "actor_id": "principal-1",
        "task_id": "00000000-0000-4000-8000-000000000001",
        "step_id": "00000000-0000-4000-8000-000000000002",
        "plan_revision": 1,
        "capability_id": "resource.search",
        "capability_version": "1.0.0",
        "arguments": {"query": "bounded query"},
        "target_effect_digest": "sha256:" + "a" * 64,
    }
    values.update(overrides)
    return CapabilityInvocation(**values)


def test_default_capability_service_fails_closed_without_canonical_bindings():
    with pytest.raises(RuntimeError, match="not configured"):
        LandingCapabilityService().invoke(object(), invocation())


class Registry:
    def resolve(self, capability_id, version):
        return {"id": capability_id, "version": version}


class Policy:
    def __init__(self, decision):
        self.decision = decision

    def evaluate(self, **kwargs):
        return self.decision


class Approvals:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    def consume_once(self, db, **kwargs):
        self.calls.append((db, kwargs))
        return self.allowed


class Executor:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or CapabilityExecutionResult("succeeded", {"items": []})

    def invoke(self, db, **kwargs):
        self.calls.append((db, kwargs))
        return self.result


def configured_service(*, tier="A0", allowed=True, enabled=True,
                       approval_allowed=True, step_up_verified=False, result=None):
    decision = CapabilityPolicyDecision(
        allowed=allowed, capability_id="resource.search",
        capability_version="1.0.0", risk_tier=tier,
        permission="resource.read", feature_enabled=enabled,
        step_up_verified=step_up_verified,
    )
    approvals = Approvals(approval_allowed)
    executor = Executor(result)
    service = LandingCapabilityService(
        registry=Registry(), policy=Policy(decision),
        approvals=approvals, executor=executor,
    )
    return service, approvals, executor


def test_a0_invocation_uses_only_injected_canonical_executor():
    service, approvals, executor = configured_service()
    db = object()
    result = service.invoke(db, invocation())
    assert result.status == "succeeded"
    assert executor.calls and executor.calls[0][0] is db
    assert approvals.calls == []


@pytest.mark.parametrize("tier", ["A2"])
def test_a2_a3_require_plan_bound_one_time_approval(tier):
    service, approvals, executor = configured_service(tier=tier)
    db = object()
    result = service.invoke(db, invocation(),)
    assert result.status == "succeeded"
    assert len(approvals.calls) == 1
    approval_db, claims = approvals.calls[0]
    assert approval_db is db
    assert claims["actor_id"] == "principal-1"
    assert claims["task_id"] == "00000000-0000-4000-8000-000000000001"
    assert claims["step_id"] == "00000000-0000-4000-8000-000000000002"
    assert claims["plan_revision"] == 1
    assert claims["capability_version"] == "1.0.0"
    assert claims["argument_digest"].startswith("sha256:")
    assert claims["target_effect_digest"] == "sha256:" + "a" * 64


def test_invalid_approval_denies_before_executor_call():
    service, approvals, executor = configured_service(tier="A2", approval_allowed=False)
    with pytest.raises(PermissionError, match="approval"):
        service.invoke(object(), invocation())
    assert len(approvals.calls) == 1
    assert executor.calls == []


@pytest.mark.parametrize(
    ("tier", "allowed", "enabled"),
    [("A4", True, True), ("A1", False, True), ("A1", True, False), ("unknown", True, True)],
)
def test_policy_denials_and_unknown_risk_fail_closed(tier, allowed, enabled):
    service, _approvals, executor = configured_service(tier=tier, allowed=allowed, enabled=enabled)
    with pytest.raises(PermissionError):
        service.invoke(object(), invocation())
    assert executor.calls == []


def test_unknown_capability_fails_closed():
    class EmptyRegistry:
        def resolve(self, *_):
            return None

    service, _approvals, executor = configured_service()
    service._registry = EmptyRegistry()
    with pytest.raises(PermissionError, match="Unknown"):
        service.invoke(object(), invocation())
    assert executor.calls == []


def test_oversized_or_non_json_arguments_are_rejected_before_registry():
    service, _approvals, executor = configured_service()
    with pytest.raises(ValueError, match="exceed"):
        service.invoke(object(), invocation(arguments={"blob": "x" * 9000}))
    with pytest.raises(ValueError, match="valid JSON"):
        service.invoke(object(), invocation(arguments={"value": float("nan")}))
    assert executor.calls == []


def test_invalid_or_oversized_runtime_result_is_rejected():
    bad = CapabilityExecutionResult("succeeded", {"blob": "x" * 9000})
    service, _approvals, executor = configured_service(result=bad)
    with pytest.raises(ValueError, match="exceeds"):
        service.invoke(object(), invocation())
    assert len(executor.calls) == 1


def test_a3_is_denied_without_verified_step_up_even_with_approval():
    service, approvals, executor = configured_service(tier="A3", approval_allowed=True)
    with pytest.raises(PermissionError, match="denied"):
        service.invoke(object(), invocation())
    assert approvals.calls == []
    assert executor.calls == []


def test_a3_can_only_pass_policy_after_step_up_is_verified():
    service, approvals, executor = configured_service(
        tier="A3", approval_allowed=True, step_up_verified=True
    )
    result = service.invoke(object(), invocation())
    assert result.status == "succeeded"
    assert len(approvals.calls) == 1
    assert len(executor.calls) == 1


def test_target_effect_digest_must_be_canonical_sha256():
    service, _approvals, executor = configured_service()
    with pytest.raises(ValueError, match="digest"):
        service.invoke(object(), invocation(target_effect_digest="sha256:bad"))
    assert executor.calls == []
