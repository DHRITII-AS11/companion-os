"""Purpose-bound model adapter over the existing Companion OS LLM client."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
import json
import time

from app.llm import ModelProviderError, complete_json, model_is_configured


class ModelAdapter(Protocol):
    def complete(self, *, purpose: str, system_prompt: str, payload: dict[str, Any],
                 max_output_tokens: int, deadline_ms: int) -> "ModelResult": ...


@dataclass(frozen=True)
class ModelResult:
    content: dict[str, Any]
    provider_configured: bool
    latency_ms: int
    model: str | None = None


class ExistingLLMAdapter:
    """No second HTTP client, provider credentials, or automatic provider failover."""
    _PURPOSE_BUDGETS = {
        "response_synthesis": (1200, 45_000, 40_000),
        "intent_classification": (300, 15_000, 8_000),
        "plan_proposal": (900, 30_000, 20_000),
        "capability_argument_draft": (500, 15_000, 8_000),
    }

    def complete(self, *, purpose: str, system_prompt: str, payload: dict[str, Any],
                 max_output_tokens: int = 1200, deadline_ms: int = 45_000) -> ModelResult:
        if purpose not in self._PURPOSE_BUDGETS:
            raise ValueError("Unsupported model purpose")
        token_cap, deadline_cap, context_cap = self._PURPOSE_BUDGETS[purpose]
        if max_output_tokens < 1 or max_output_tokens > token_cap:
            raise ValueError("Model output budget exceeds purpose policy")
        if deadline_ms < 1 or deadline_ms > deadline_cap:
            raise ValueError("Model deadline exceeds purpose policy")
        encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        if len(encoded) > context_cap:
            raise ValueError("Model context exceeds purpose policy")
        if not model_is_configured():
            raise ModelProviderError("The landing model provider is not configured.")
        started = time.monotonic()
        # Existing adapter owns provider URL validation, credentials, timeout and redirects.
        content = complete_json(system_prompt, encoded, max_tokens=max_output_tokens)
        if not isinstance(content, dict) or len(json.dumps(content, ensure_ascii=False)) > 16_000:
            raise ModelProviderError("Model output is invalid or oversized.")
        return ModelResult(content=content, provider_configured=True,
                           latency_ms=max(0, int((time.monotonic() - started) * 1000)))


def default_model_adapter() -> ExistingLLMAdapter:
    return ExistingLLMAdapter()
