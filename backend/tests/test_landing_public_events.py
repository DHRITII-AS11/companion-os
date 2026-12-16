"""Public SSE event projection must preserve cursors and redact private payloads."""
from app.landing.orchestration.store import public_task_event


def sample(event_type="task.completed", payload=None):
    return {
        "event_id": "event-123", "event_version": 1,
        "task_id": "task-123", "conversation_id": "conversation-123",
        "sequence": 7, "occurred_at": "2026-12-15T10:00:00+00:00",
        "type": event_type,
        "payload": payload if payload is not None else {
            "status": "completed", "evidence_count": 2,
            "prompt": "private prompt", "chain_of_thought": "hidden reasoning",
            "api_key": "secret", "tool_result": {"private": "data"},
        },
    }


def test_public_event_keeps_contract_envelope_and_only_allowlisted_payload_fields():
    event = public_task_event(sample())
    assert event == {
        "event_id": "event-123", "event_version": 1,
        "task_id": "task-123", "conversation_id": "conversation-123",
        "sequence": 7, "occurred_at": "2026-12-15T10:00:00+00:00",
        "type": "task.completed",
        "payload": {"status": "completed", "evidence_count": 2},
    }
    assert "private prompt" not in str(event)
    assert "hidden reasoning" not in str(event)
    assert "secret" not in str(event)


def test_public_event_rejects_unknown_types_and_invalid_envelope():
    assert public_task_event(sample("response.delta", {"delta": "secret"})) is None
    invalid = sample()
    invalid["sequence"] = True
    assert public_task_event(invalid) is None


def test_public_event_filters_unsafe_values_and_unknown_fields():
    event = public_task_event(sample("task.step.progress", {
        "phase": "tool execution", "prompt": "do not expose",
    }))
    assert event["payload"] == {}
    event = public_task_event(sample("task.failed", {
        "code": "provider_exception_with_secret", "traceback": "private",
    }))
    assert event["payload"] == {}
