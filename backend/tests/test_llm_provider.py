import json
import httpx
import pytest

from app import llm


def _response(status=200, content='{"reply":"ok"}'):
    return httpx.Response(
        status,
        json={"choices": [{"message": {"content": content}}]},
        request=httpx.Request("POST", "https://provider.example/v1/chat/completions"),
    )


def test_complete_json_retries_transient_status_and_succeeds(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_api_key", "K" * 40)
    monkeypatch.setattr(llm.settings, "ai_model", "test-model")
    monkeypatch.setattr(llm.settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr(llm.time, "sleep", lambda _delay: None)
    responses = iter([_response(503), _response(200)])
    calls = []
    def fake_post(*args, **kwargs):
        calls.append(kwargs)
        return next(responses)
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.complete_json("system", "user") == {"reply": "ok"}
    assert len(calls) == 2


def test_complete_json_bounds_token_budget(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_api_key", "K" * 40)
    monkeypatch.setattr(llm.settings, "ai_model", "test-model")
    monkeypatch.setattr(llm.settings, "ai_base_url", "https://provider.example/v1")
    seen = {}
    def fake_post(*args, **kwargs):
        seen.update(kwargs["json"])
        return _response()
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    llm.complete_json("system", "user", max_tokens=100_000)
    assert seen["max_tokens"] == llm._MAX_COMPLETION_TOKENS


def test_complete_json_does_not_retry_non_transient_client_error(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_api_key", "K" * 40)
    monkeypatch.setattr(llm.settings, "ai_model", "test-model")
    monkeypatch.setattr(llm.settings, "ai_base_url", "https://provider.example/v1")
    calls = []
    def fake_post(*args, **kwargs):
        calls.append(1)
        return _response(400)
    monkeypatch.setattr(llm.httpx, "post", fake_post)
    with pytest.raises(llm.ModelProviderError, match="HTTP 400"):
        llm.complete_json("system", "user")
    assert len(calls) == 1


def test_complete_json_rejects_non_object_and_oversized_response(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_api_key", "K" * 40)
    monkeypatch.setattr(llm.settings, "ai_model", "test-model")
    monkeypatch.setattr(llm.settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: _response(content='["not","object"]'))
    with pytest.raises(llm.ModelProviderError, match="JSON object"):
        llm.complete_json("system", "user")


def test_vision_rejects_unsupported_mime_before_provider_call(monkeypatch):
    monkeypatch.setattr(llm.settings, "ai_api_key", "K" * 40)
    monkeypatch.setattr(llm.settings, "ai_model", "test-model")
    monkeypatch.setattr(llm.settings, "ai_base_url", "https://provider.example/v1")
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: pytest.fail("provider must not be called"))
    with pytest.raises(llm.ModelProviderError, match="Unsupported vision image type"):
        llm.complete_vision_json("system", "user", "image/svg+xml", b"<svg/>")
