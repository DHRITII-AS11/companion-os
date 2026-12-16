"""Canonical Landing capability registry, policy and execution binding tests."""
import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Memory, Resource, UserIdentity
from app.landing.orchestration.capabilities import (
    CapabilityInvocation,
    default_landing_capability_service,
)
from app.landing.orchestration.canonical_capabilities import (
    CANONICAL_CAPABILITY_REGISTRY,
    CANONICAL_CAPABILITY_POLICY,
    CANONICAL_CAPABILITY_APPROVALS,
    CANONICAL_CAPABILITY_EXECUTOR,
    issue_plan_bound_approval,
)
from app.landing.orchestration.store import canonical_digest


def _principal(db, actor_id):
    identity = db.get(UserIdentity, actor_id)
    if identity is None:
        db.add(UserIdentity(id=actor_id, handle=actor_id, display_name="Capability Test"))
        db.commit()
    db.info["principal_id"] = actor_id


def test_default_landing_service_injects_all_canonical_runtime_services():
    service = default_landing_capability_service()
    assert service._registry is CANONICAL_CAPABILITY_REGISTRY
    assert service._policy is CANONICAL_CAPABILITY_POLICY
    assert service._approvals is CANONICAL_CAPABILITY_APPROVALS
    assert service._executor is CANONICAL_CAPABILITY_EXECUTOR


def test_registry_exposes_only_two_read_only_principal_capabilities(monkeypatch):
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "true")
    actor_id = "landing-capability-registry-owner"
    with SessionLocal() as db:
        _principal(db, actor_id)
    descriptors = CANONICAL_CAPABILITY_REGISTRY.list_available(actor_id)
    assert {item.capability_id for item in descriptors} == {
        "resource.search", "memory.search",
    }
    assert all(item.risk_tier == "A1" for item in descriptors)
    assert all(not item.guest_allowed and not item.requires_confirmation for item in descriptors)
    assert CANONICAL_CAPABILITY_REGISTRY.list_available("inactive-or-unknown") == []


def test_registry_feature_gate_is_default_deny_when_disabled(monkeypatch):
    actor_id = "landing-capability-feature-gate"
    with SessionLocal() as db:
        _principal(db, actor_id)
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "false")
    assert CANONICAL_CAPABILITY_REGISTRY.list_available(actor_id) == []
    assert CANONICAL_CAPABILITY_REGISTRY.resolve("resource.search", "1.0.0") is None


def test_policy_rejects_unregistered_risk_and_malformed_arguments(monkeypatch):
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "true")
    capability = CANONICAL_CAPABILITY_REGISTRY.resolve("resource.search", "1.0.0")
    assert capability is not None
    actor_id = "landing-capability-policy-owner"
    with SessionLocal() as db:
        _principal(db, actor_id)
    allowed = CANONICAL_CAPABILITY_POLICY.evaluate(
        actor_id=actor_id, capability=capability, arguments={"query": "project"},
    )
    assert allowed.allowed and allowed.risk_tier == "A1"
    denied = CANONICAL_CAPABILITY_POLICY.evaluate(
        actor_id=actor_id, capability=capability, arguments={"query": " ", "owner_id": "other"},
    )
    assert not denied.allowed
    inactive = CANONICAL_CAPABILITY_POLICY.evaluate(
        actor_id="unknown-principal", capability=capability, arguments={"query": "project"},
    )
    assert not inactive.allowed


def test_executor_and_service_never_return_another_principals_resources_or_memory(monkeypatch):
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "true")
    actor_id = "landing-capability-private-owner"
    other_id = "landing-capability-other-owner"
    with SessionLocal() as db:
        for owner in (actor_id, other_id):
            if db.get(UserIdentity, owner) is None:
                db.add(UserIdentity(id=owner, handle=owner, display_name=owner))
        db.commit()
        db.add_all([
            Resource(owner_id=actor_id, resource_type="workspace", title="private-alpha-project",
                     status="active", payload={}),
            Resource(owner_id=other_id, resource_type="workspace", title="private-alpha-secret",
                     status="active", payload={}),
            Memory(owner_id=actor_id, category="note", content="alpha owner memory marker", importance=4),
            Memory(owner_id=other_id, category="note", content="alpha other memory marker", importance=5),
        ])
        db.commit()
        db.info["principal_id"] = actor_id
        service = default_landing_capability_service()
        invocation = CapabilityInvocation(
            actor_id=actor_id, task_id="task-capability-1", step_id="step-capability-1",
            plan_revision=1, capability_id="resource.search", capability_version="1.0.0",
            arguments={"query": "private-alpha"},
            target_effect_digest=canonical_digest({"query": "private-alpha"}),
            expected_risk_tier="A1",
        )
        resource_result = service.invoke(db, invocation)
        resource_titles = {item["title"] for item in resource_result.result["items"]}
        assert resource_titles == {"private-alpha-project"}

        memory_invocation = CapabilityInvocation(
            actor_id=actor_id, task_id="task-capability-2", step_id="step-capability-2",
            plan_revision=1, capability_id="memory.search", capability_version="1.0.0",
            arguments={"query": "alpha owner memory"},
            target_effect_digest=canonical_digest({"query": "alpha owner memory"}),
            expected_risk_tier="A1",
        )
        memory_result = service.invoke(db, memory_invocation)
        memory_content = {item["content"] for item in memory_result.result["items"]}
        assert memory_content == {"alpha owner memory marker"}


def test_executor_rejects_database_principal_mismatch(monkeypatch):
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "true")
    actor_id = "landing-capability-context-owner"
    with SessionLocal() as db:
        _principal(db, actor_id)
        db.info["principal_id"] = "different-principal"
        capability = CANONICAL_CAPABILITY_REGISTRY.resolve("resource.search", "1.0.0")
        assert capability is not None
        with pytest.raises(PermissionError, match="principal context"):
            CANONICAL_CAPABILITY_EXECUTOR.invoke(
                db, actor_id=actor_id, capability=capability,
                arguments={"query": "project"}, idempotency_key="read-only",
            )


def test_unregistered_write_capabilities_are_denied_and_approvals_are_plan_bound_once(monkeypatch):
    monkeypatch.setenv("LANDING_CAPABILITIES_ENABLED", "true")
    service = default_landing_capability_service()
    actor_id = "landing-capability-approval-owner"
    with SessionLocal() as db:
        _principal(db, actor_id)
        with pytest.raises(PermissionError, match="Unknown or unavailable"):
            service.invoke(db, CapabilityInvocation(
                actor_id=actor_id, task_id="task", step_id="step", plan_revision=1,
                capability_id="workspace.create", capability_version="1.0.0",
                arguments={"title": "Should not run"},
                target_effect_digest=canonical_digest({"title": "Should not run"}),
                expected_risk_tier="A2",
            ))
        argument_digest = canonical_digest({"title": "approved target"})
        effect_digest = canonical_digest({"resource_id": 42})
        approval_id = issue_plan_bound_approval(
            db, actor_id=actor_id, task_id="task-approval", step_id="step-approval",
            plan_revision=3, capability_id="future.write", capability_version="1.0.0",
            argument_digest=argument_digest, target_effect_digest=effect_digest,
            approved_by=actor_id,
        )
        assert approval_id
        assert CANONICAL_CAPABILITY_APPROVALS.consume_once(
            db, actor_id=actor_id, task_id="task-approval", step_id="step-approval",
            plan_revision=3, capability_id="future.write", capability_version="1.0.0",
            argument_digest=argument_digest, target_effect_digest=effect_digest,
        ) is True
        db.commit()
        assert CANONICAL_CAPABILITY_APPROVALS.consume_once(
            db, actor_id=actor_id, task_id="task-approval", step_id="step-approval",
            plan_revision=3, capability_id="future.write", capability_version="1.0.0",
            argument_digest=argument_digest, target_effect_digest=effect_digest,
        ) is False
        assert CANONICAL_CAPABILITY_APPROVALS.consume_once(
            db, actor_id=actor_id, task_id="task-approval", step_id="step-approval",
            plan_revision=4, capability_id="future.write", capability_version="1.0.0",
            argument_digest=argument_digest, target_effect_digest=effect_digest,
        ) is False
