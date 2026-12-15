"""Regression tests for Phase 4 bounded multi-agent orchestration."""
import pytest

from app.landing.orchestration.agents import (
    AgentApprovalGate, AgentAuthorization, AgentDescriptor, AgentOrchestrator,
    AgentPlanStep, AgentRunResult,
)
from app.landing.intelligence.verification import Evidence


class Catalog:
    def resolve(self, agent_id, version):
        risk = {"sensitive": "A2", "admin": "A3", "never": "A4"}.get(agent_id, "A0")
        return AgentDescriptor(agent_id, version, f"{agent_id} purpose", risk_tier=risk,
                               tool_permissions=("knowledge.read",), max_attempts=2)


class Policy:
    def __init__(self, allowed=True, step_up=False):
        self.allowed, self.step_up = allowed, step_up

    def authorize(self, **kwargs):
        return AgentAuthorization(self.allowed, self.step_up)


class Approvals:
    def __init__(self, allowed=True):
        self.allowed, self.calls = allowed, []

    def consume_once(self, **kwargs):
        self.calls.append(kwargs)
        return self.allowed


class Runner:
    def __init__(self, outcomes=None):
        self.outcomes = outcomes or {}
        self.calls = []

    def run(self, **kwargs):
        self.calls.append(kwargs)
        sequence = self.outcomes.get(kwargs["step_id"], [AgentRunResult("succeeded", {"value": kwargs["step_id"]}, verified=True)])
        result = sequence.pop(0) if len(sequence) > 1 else sequence[0]
        if result.status == "succeeded" and result.verified and not result.evidence:
            result = AgentRunResult(
                result.status, result.output, result.verified, result.retryable,
                result.error_code,
                (Evidence(
                    kind="canonical_execution", reference="execution:" + kwargs["idempotency_key"],
                    outcome="agent_step:" + kwargs["step_id"], authoritative=True,
                    actor_id=kwargs["actor_id"], task_id=kwargs["task_id"],
                ),),
            )
        return result


def build(*, policy=None, approvals=None, runner=None, parallelism=3):
    return AgentOrchestrator(
        catalog=Catalog(), policy=policy or Policy(),
        approvals=approvals or Approvals(), runner=runner or Runner(),
        max_parallelism=parallelism,
    )


def step(step_id, *, dependencies=(), tier="A0", agent="research"):
    return AgentPlanStep(step_id, agent, "1.0.0", {"query": step_id}, tuple(dependencies), tier)


def execute(orchestrator, steps, **kwargs):
    snapshots = []
    result = orchestrator.execute(
        actor_id="principal-1", task_id="task-1", plan_revision=1,
        steps=steps, checkpoint=snapshots.append, **kwargs,
    )
    return result, snapshots


def test_sequential_and_dependency_order_are_enforced():
    runner = Runner()
    result, snapshots = execute(build(runner=runner), [
        step("first"), step("second", dependencies=("first",)),
    ])
    assert result["status"] == "completed"
    assert [call["step_id"] for call in runner.calls] == ["first", "second"]
    assert runner.calls[1]["dependency_outputs"]["first"]["value"] == "first"
    assert snapshots[0]["status"] == "planning"
    assert snapshots[-1]["status"] == "completed"


def test_independent_steps_run_in_same_parallel_wave():
    runner = Runner()
    result, _ = execute(build(runner=runner, parallelism=2), [step("a"), step("b")])
    assert result["status"] == "completed"
    assert {call["step_id"] for call in runner.calls} == {"a", "b"}


@pytest.mark.parametrize("steps", [
    [step("same"), step("same")],
    [step("a", dependencies=("missing",))],
    [step("a", dependencies=("b",)), step("b", dependencies=("a",))],
])
def test_duplicate_unknown_and_cyclic_plans_are_rejected_before_agent_runs(steps):
    runner = Runner()
    snapshots = []
    with pytest.raises(ValueError):
        build(runner=runner).execute(
            actor_id="principal-1", task_id="task-1", plan_revision=1,
            steps=steps, checkpoint=snapshots.append,
        )
    assert runner.calls == []
    assert snapshots == []


def test_a2_requires_exact_plan_bound_approval():
    approvals = Approvals()
    result, _ = execute(build(approvals=approvals), [step("sensitive", tier="A2", agent="sensitive")])
    assert result["status"] == "completed"
    assert approvals.calls[0]["plan_revision"] == 1
    assert approvals.calls[0]["step_id"] == "sensitive"
    assert approvals.calls[0]["input_digest"].startswith("sha256:")


def test_missing_approval_blocks_step_and_skips_dependents():
    runner = Runner()
    result, _ = execute(build(approvals=Approvals(False), runner=runner), [
        step("sensitive", tier="A2", agent="sensitive"), step("after", dependencies=("sensitive",)),
    ])
    assert result["status"] == "failed"
    assert result["step_statuses"] == {"sensitive": "awaiting_approval", "after": "skipped"}
    assert runner.calls == []


def test_a3_requires_step_up_and_a4_is_always_denied():
    runner = Runner()
    result, _ = execute(build(runner=runner), [step("admin", tier="A3", agent="admin")])
    assert result["step_statuses"]["admin"] == "blocked"
    assert runner.calls == []
    result, _ = execute(build(policy=Policy(step_up=True), runner=runner), [step("never", tier="A4", agent="never")])
    assert result["step_statuses"]["never"] == "blocked"
    assert runner.calls == []


def test_retry_is_bounded_and_only_for_explicitly_retryable_failure():
    runner = Runner(outcomes={"retry": [
        AgentRunResult("failed", retryable=True, error_code="TRANSIENT"),
        AgentRunResult("succeeded", {"ok": True}, verified=True),
    ]})
    result, _ = execute(build(runner=runner), [step("retry")])
    assert result["status"] == "completed"
    assert result["attempts"]["retry"] == 2
    assert len(runner.calls) == 2


def test_unknown_runtime_exception_is_not_retried():
    class Exploding:
        def __init__(self):
            self.calls = 0

        def run(self, **kwargs):
            self.calls += 1
            raise TimeoutError("side-effect outcome unknown")

    runner = Exploding()
    result, _ = execute(build(runner=runner), [step("uncertain")])
    assert result["step_statuses"]["uncertain"] == "failed"
    assert runner.calls == 1


def test_unverified_output_never_counts_as_completed():
    runner = Runner(outcomes={"weak": [AgentRunResult("succeeded", {"claim": "done"}, verified=False)]})
    result, _ = execute(build(runner=runner), [step("weak")])
    assert result["step_statuses"]["weak"] == "unverified"
    assert result["status"] == "failed"
    assert result["outputs"] == {}


def test_conflicting_shared_state_patches_are_reported_not_overwritten():
    runner = Runner(outcomes={
        "one": [AgentRunResult("succeeded", {"state_patch": {"decision": "left"}}, verified=True)],
        "two": [AgentRunResult("succeeded", {"state_patch": {"decision": "right"}}, verified=True)],
    })
    result, _ = execute(build(runner=runner, parallelism=2), [step("one"), step("two")])
    assert result["status"] == "partially_completed"
    assert result["shared_state"] == {}
    assert result["conflicts"]["decision"] == ["two"]


def test_cancellation_prevents_later_waves():
    runner = Runner()
    checks = {"count": 0}

    def cancelled():
        checks["count"] += 1
        return checks["count"] > 3

    result, _ = execute(build(runner=runner), [
        step("first"), step("second", dependencies=("first",)),
    ], is_cancelled=cancelled)
    assert result["status"] == "cancelled"
    assert result["step_statuses"]["second"] == "cancelled"


def test_checkpoint_failure_stops_execution_and_propagates():
    runner = Runner()

    def checkpoint(snapshot):
        if snapshot["status"] == "executing":
            raise RuntimeError("database checkpoint unavailable")

    with pytest.raises(RuntimeError, match="checkpoint"):
        build(runner=runner).execute(
            actor_id="principal-1", task_id="task-1", plan_revision=1,
            steps=[step("first"), step("second", dependencies=("first",))],
            checkpoint=checkpoint,
        )
    assert len(runner.calls) == 1


def test_model_cannot_lower_agent_risk_tier_below_trusted_descriptor():
    class HighRiskCatalog:
        def resolve(self, agent_id, version):
            return AgentDescriptor(agent_id, version, "sensitive agent", risk_tier="A3")

    runner = Runner()
    orchestrator = AgentOrchestrator(
        catalog=HighRiskCatalog(), policy=Policy(step_up=True), approvals=Approvals(), runner=runner,
    )
    with pytest.raises(ValueError, match="descriptor"):
        orchestrator.execute(
            actor_id="principal-1", task_id="task-1", plan_revision=1,
            steps=[step("lowered", tier="A0")], checkpoint=lambda _: None,
        )
    assert runner.calls == []



def test_agent_success_requires_authoritative_task_bound_evidence_not_boolean_claim():
    foreign = Evidence(
        kind="agent_claim", reference="agent:claim", outcome="agent_step:weak",
        authoritative=True, actor_id="another-principal", task_id="task-1",
    )
    runner = Runner(outcomes={"weak": [
        AgentRunResult("succeeded", {"claim": "done"}, verified=True, evidence=(foreign,))
    ]})
    result, _ = execute(build(runner=runner), [step("weak")])
    assert result["step_statuses"]["weak"] == "unverified"
    assert result["errors"]["weak"] == "AUTHORITATIVE_EVIDENCE_REQUIRED"


def test_agent_success_with_matching_authoritative_evidence_is_verified():
    result, _ = execute(build(), [step("evidenced")])
    assert result["step_statuses"]["evidenced"] == "completed"
    assert result["status"] == "completed"
