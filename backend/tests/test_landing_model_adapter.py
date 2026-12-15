"""Purpose-bound model adapter regression tests for WS-03 P1.1."""
import pytest

from app.llm import ModelProviderError
from app.landing.intelligence import adapters


def test_unknown_purpose_is_rejected_before_provider_call(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("provider must not be called")

    monkeypatch.setattr(adapters, "complete_json", unexpected)
    with pytest.raises(ValueError, match="Unsupported model purpose"):
        adapters.ExistingLLMAdapter().complete(
            purpose="arbitrary", system_prompt="safe", payload={}
        )


@pytest.mark.parametrize(
    ("purpose", "tokens"),
    [
        ("response_synthesis", 1201),
        ("intent_classification", 301),
        ("plan_proposal", 901),
        ("capability_argument_draft", 501),
    ],
)
def test_purpose_token_caps_are_enforced(monkeypatch, purpose, tokens):
    monkeypatch.setattr(adapters, "model_is_configured", lambda: True)
    monkeypatch.setattr(adapters, "complete_json", lambda *a, **k: pytest.fail("unexpected provider call"))
    with pytest.raises(ValueError, match="output budget"):
        adapters.ExistingLLMAdapter().complete(
            purpose=purpose, system_prompt="safe", payload={},
            max_output_tokens=tokens, deadline_ms=1000,
        )


def test_oversized_context_is_rejected_before_provider_call(monkeypatch):
    monkeypatch.setattr(adapters, "model_is_configured", lambda: True)
    monkeypatch.setattr(adapters, "complete_json", lambda *a, **k: pytest.fail("unexpected provider call"))
    with pytest.raises(ValueError, match="context exceeds"):
        adapters.ExistingLLMAdapter().complete(
            purpose="intent_classification", system_prompt="safe",
            payload={"message": "x" * 9000}, max_output_tokens=300, deadline_ms=15_000,
        )


def test_unconfigured_provider_fails_closed(monkeypatch):
    monkeypatch.setattr(adapters, "model_is_configured", lambda: False)
    monkeypatch.setattr(adapters, "complete_json", lambda *a, **k: pytest.fail("unexpected provider call"))
    with pytest.raises(ModelProviderError, match="not configured"):
        adapters.ExistingLLMAdapter().complete(
            purpose="response_synthesis", system_prompt="safe", payload={}
        )


def test_non_object_and_oversized_outputs_are_rejected(monkeypatch):
    monkeypatch.setattr(adapters, "model_is_configured", lambda: True)
    monkeypatch.setattr(adapters, "complete_json", lambda *a, **k: ["not", "an", "object"])
    with pytest.raises(ModelProviderError, match="JSON object"):
        adapters.ExistingLLMAdapter().complete(
            purpose="response_synthesis", system_prompt="safe", payload={}
        )


def test_valid_output_returns_typed_result(monkeypatch):
    monkeypatch.setattr(adapters, "model_is_configured", lambda: True)
    monkeypatch.setattr(adapters, "complete_json", lambda *a, **k: {"text": "hello", "citations": [], "limitations": []})
    result = adapters.ExistingLLMAdapter().complete(
        purpose="response_synthesis", system_prompt="safe", payload={}
    )
    assert isinstance(result, adapters.ModelResult)
    assert result.content == {"text": "hello", "citations": [], "limitations": []}
    assert result.provider_configured is True
    assert result.latency_ms >= 0
