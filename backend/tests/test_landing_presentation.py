"""Tests for shared CompanionState and dynamic capability-card projections."""
import pytest

from app.landing.orchestration.presentation import (
    COMPANION_STATES, build_dynamic_card_signals, derive_companion_state,
)
from app.landing.orchestration.tools import ToolDescriptor, ToolRegistry


def task(status="planning"):
    return {
        "task_id": "task-123", "conversation_id": "conversation-123",
        "status": status, "status_version": 4,
    }


@pytest.mark.parametrize("status,expected", [
    ("accepted", "planning"),
    ("planning", "planning"),
    ("awaiting_approval", "awaiting_approval"),
    ("executing", "working"),
    ("verifying", "working"),
    ("completed", "idle"),
    ("partially_completed", "degraded"),
    ("failed", "error"),
    ("cancelled", "idle"),
    ("rejected", "error"),
])
def test_companion_state_is_derived_from_actual_backend_task_status(status, expected):
    state = derive_companion_state(task(status))
    assert state.state == expected
    assert state.task_status == status
    assert state.task_id == "task-123"
    assert state.source == "task_snapshot"
    assert state.state in COMPANION_STATES


def test_voice_overlay_requires_explicit_verified_voice_lifecycle_value():
    assert derive_companion_state(task("planning"), voice_state="listening").state == "listening"
    assert derive_companion_state(task("executing"), voice_state="speaking").state == "speaking"
    with pytest.raises(ValueError, match="verified"):
        derive_companion_state(task("planning"), voice_state="thinking")


def test_idle_state_without_task_and_invalid_task_snapshots():
    assert derive_companion_state(task=None).state == "idle"
    assert derive_companion_state(task=None, voice_state="listening").state == "listening"
    with pytest.raises(ValueError, match="snapshot"):
        derive_companion_state(task={"status": "planning"})


def descriptor(tool_id, description, risk="A0", owner="knowledge_hub"):
    return ToolDescriptor(
        tool_id=tool_id, version="1.0.0", description=description,
        input_schema={"type": "object", "properties": {}},
        output_schema={"type": "object", "properties": {}},
        permission_requirements=("read",), execution_environment="in_process",
        timeout_seconds=10, rate_limit_count=10, rate_limit_window_seconds=60,
        available=True, risk_classification=risk, module_owner=owner,
    )


class Catalogue:
    def __init__(self, rows):
        self.rows = rows

    def list_available(self, actor_id):
        assert actor_id == "principal-1"
        return self.rows

    def resolve(self, capability_id, version):
        return next((item for item in self.rows
                     if item.capability_id == capability_id
                     and item.capability_version == version), None)


class Metadata:
    def __init__(self, descriptors):
        self.descriptors = descriptors

    def describe(self, capability):
        return self.descriptors[capability.capability_id]


class Classifier:
    def classify(self, message):
        return {
            "intent": "knowledge_search", "confidence": 0.91,
            "entities": ["project"], "source": "model_advisory",
        }


def registry():
    descriptors = {
        "knowledge.search": descriptor("knowledge.search", "Search project knowledge", "A0"),
        "workspace.create": descriptor("workspace.create", "Create a project workspace", "A2", "workspaces"),
        "system.reset": descriptor("system.reset", "Reset the system", "A4", "platform"),
    }
    rows = [
        type("Capability", (), {"capability_id": item.tool_id, "capability_version": item.version})()
        for item in descriptors.values()
    ]
    return ToolRegistry(catalogue=Catalogue(rows), metadata=Metadata(descriptors))


def test_dynamic_card_signals_use_only_actor_visible_canonical_descriptors():
    signals = build_dynamic_card_signals(
        message="Search my project knowledge",
        actor_id="principal-1", registry=registry(), task=task("executing"),
        classifier=Classifier(),
    )
    assert signals["intent"] == {
        "label": "knowledge_search", "confidence": 0.91, "source": "model_advisory",
    }
    ids = {item["id"] for item in signals["relevant_capabilities"]}
    assert ids == {"knowledge.search", "workspace.create"}
    assert all(item["capability_id"] == "knowledge.search"
               for item in signals["recommended_next_actions"])
    assert signals["execution_state"]["companion_state"] == "working"
    restrictions = {item["capability_id"]: item["restriction"]
                    for item in signals["capability_restrictions"]}
    assert restrictions["workspace.create"] == "approval_required"
    assert signals["available_demonstrations"] == []


def test_model_intent_failure_falls_back_without_fabricating_capabilities():
    class BrokenClassifier:
        def classify(self, message):
            raise RuntimeError("private model details")
    signals = build_dynamic_card_signals(
        message="Something unrelated", actor_id="principal-1",
        registry=registry(), classifier=BrokenClassifier(),
    )
    assert signals["intent"]["label"] == "general"
    assert signals["intent"]["confidence"] == 0.0
    assert all(item["id"] in {"knowledge.search", "workspace.create", "system.reset"}
               for item in signals["relevant_capabilities"])


def test_untrusted_actor_and_invalid_request_fail_closed():
    with pytest.raises(PermissionError):
        build_dynamic_card_signals(message="Search", actor_id="", registry=registry())
    with pytest.raises(ValueError):
        build_dynamic_card_signals(message=" ", actor_id="principal-1", registry=registry())
