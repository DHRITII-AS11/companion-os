"""Purpose-bound model adapter over the existing Companion OS LLM client."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Protocol
import json
import logging
import time
import uuid

from app.llm import ModelProviderError, complete_json, model_is_configured

logger = logging.getLogger(__name__)
MAX_OUTPUT_CHARS = 16_000


class ModelAdapter(Protocol):
    def complete(self, *, purpose: str, system_prompt: str, payload: dict[str, Any],
                 max_output_tokens: int, deadline_ms: int) -> "ModelResult": ...


@dataclass(frozen=True)
class ModelResult:
    content: dict[str, Any]
    provider_configured: bool
    latency_ms: int
    model: str | None = None
    correlation_id: str | None = None


class ExistingLLMAdapter:
    """No second HTTP client, provider credentials, or automatic provider failover."""
    _PURPOSE_BUDGETS = {
        "response_synthesis": (1200, 45_000, 40_000),
        "intent_classification": (300, 15_000, 8_000),
        "plan_proposal": (900, 30_000, 20_000),
        "capability_argument_draft": (500, 15_000, 8_000),
    }

    def __init__(self, telemetry: Callable[[dict[str, Any]], None] | None = None):
        # Telemetry receives metadata only; prompts, payloads, outputs and credentials
        # are deliberately excluded from the event.
        self._telemetry = telemetry

    def _emit(self, event: dict[str, Any]) -> None:
        safe_event = {
            "purpose": event["purpose"],
            "correlation_id": event["correlation_id"],
            "status": event["status"],
            "latency_ms": event.get("latency_ms"),
        }
        logger.info("landing_model_request", extra={"landing_model": safe_event})
        if self._telemetry is not None:
            try:
                self._telemetry(safe_event)
            except Exception:
                # Observability must never change request authorization or availability.
                logger.warning("landing_model_telemetry_failed")

    def complete(self, *, purpose: str, system_prompt: str, payload: dict[str, Any],
                 max_output_tokens: int = 1200, deadline_ms: int = 45_000) -> ModelResult:
        correlation_id = "lm_" + uuid.uuid4().hex
        if purpose not in self._PURPOSE_BUDGETS:
            raise ValueError("Unsupported model purpose")
        token_cap, deadline_cap, context_cap = self._PURPOSE_BUDGETS[purpose]
        if not isinstance(max_output_tokens, int) or isinstance(max_output_tokens, bool) or not 1 <= max_output_tokens <= token_cap:
            raise ValueError("Model output budget exceeds purpose policy")
        if not isinstance(deadline_ms, int) or isinstance(deadline_ms, bool) or not 1 <= deadline_ms <= deadline_cap:
            raise ValueError("Model deadline exceeds purpose policy")
        if not isinstance(system_prompt, str) or not system_prompt.strip() or len(system_prompt) > 12_000:
            raise ValueError("Model system prompt is invalid or oversized")
        if not isinstance(payload, dict):
            raise ValueError("Model payload must be an object")
        try:
            encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Model payload is not valid bounded JSON") from exc
        if len(encoded) > context_cap:
            raise ValueError("Model context exceeds purpose policy")
        if not model_is_configured():
            self._emit({"purpose": purpose, "correlation_id": correlation_id, "status": "unconfigured"})
            raise ModelProviderError("The landing model provider is not configured.")

        started = time.monotonic()
        try:
            # The shared LLM client currently owns a fixed 45s HTTP timeout. deadline_ms
            # is validated against purpose policy but cannot shorten that transport timeout.
            content = complete_json(system_prompt, encoded, max_tokens=max_output_tokens)
            if not isinstance(content, dict):
                raise ModelProviderError("Model output must be a JSON object.")
            try:
                output = json.dumps(content, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ModelProviderError("Model output is not valid JSON.") from exc
            if len(output) > MAX_OUTPUT_CHARS:
                raise ModelProviderError("Model output is invalid or oversized.")
            _validate_purpose_output(purpose, content)
            latency_ms = max(0, int((time.monotonic() - started) * 1000))
            self._emit({"purpose": purpose, "correlation_id": correlation_id,
                        "status": "success", "latency_ms": latency_ms})
            return ModelResult(content=content, provider_configured=True,
                               latency_ms=latency_ms, correlation_id=correlation_id)
        except Exception:
            latency_ms = max(0, int((time.monotonic() - started) * 1000))
            self._emit({"purpose": purpose, "correlation_id": correlation_id,
                        "status": "failed", "latency_ms": latency_ms})
            raise


def _validate_purpose_output(purpose: str, content: dict[str, Any]) -> None:
    """Strict purpose-specific output shapes; model values remain proposals only."""
    if purpose == "response_synthesis":
        if set(content) != {"text", "citations", "limitations"}:
            raise ModelProviderError("Response synthesis output has an invalid schema.")
        if (not isinstance(content["text"], str)
                or not isinstance(content["citations"], list)
                or not isinstance(content["limitations"], list)
                or len(content["citations"]) > 8 or len(content["limitations"]) > 8
                or len(content["text"]) > 8_000
                or any(not isinstance(item, str) or len(item) > 128 for item in content["citations"])
                or any(not isinstance(item, str) or len(item) > 300 for item in content["limitations"])):
            raise ModelProviderError("Response synthesis output has an invalid schema.")
    elif purpose == "intent_classification":
        if set(content) != {"intent", "confidence", "entities"}:
            raise ModelProviderError("Intent classification output has an invalid schema.")
        confidence = content["confidence"]
        if (not isinstance(content["intent"], str) or not 1 <= len(content["intent"]) <= 80
                or isinstance(confidence, bool) or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1 or not isinstance(content["entities"], list)
                or len(content["entities"]) > 12
                or any(not isinstance(item, str) or len(item) > 80 for item in content["entities"])):
            raise ModelProviderError("Intent classification output has an invalid schema.")
    elif purpose == "plan_proposal":
        if set(content) != {"summary", "steps"}:
            raise ModelProviderError("Plan proposal output has an invalid schema.")
        steps = content["steps"]
        if (not isinstance(content["summary"], str) or len(content["summary"]) > 1000
                or not isinstance(steps, list) or len(steps) > 20):
            raise ModelProviderError("Plan proposal output has an invalid schema.")
        for step in steps:
            if not isinstance(step, dict) or not {
                "capability_id", "capability_version", "label", "risk_tier"
            }.issubset(step) or not set(step).issubset({
                "capability_id", "capability_version", "label", "risk_tier", "public_arguments"
            }):
                raise ModelProviderError("Plan proposal step has an invalid schema.")
            version = step.get("capability_version")
            if (not isinstance(step.get("capability_id"), str) or not 1 <= len(step["capability_id"]) <= 100
                    or not isinstance(version, str) or not __import__("re").fullmatch(r"^[0-9]+\\.[0-9]+\\.[0-9]+$", version)
                    or not isinstance(step.get("label"), str) or not 1 <= len(step["label"]) <= 120
                    or step.get("risk_tier") not in {"A0", "A1", "A2", "A3", "A4"}):
                raise ModelProviderError("Plan proposal step has an invalid schema.")
            arguments = step.get("public_arguments", {})
            if not isinstance(arguments, dict) or len(arguments) > 30:
                raise ModelProviderError("Plan proposal arguments have an invalid schema.")
    elif purpose == "capability_argument_draft":
        if set(content) != {"arguments"} or not isinstance(content["arguments"], dict) or len(content["arguments"]) > 30:
            raise ModelProviderError("Capability argument draft has an invalid schema.")
        try:
            encoded = json.dumps(content["arguments"], ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ModelProviderError("Capability argument draft is not valid JSON.") from exc
        if len(encoded) > 8_000:
            raise ModelProviderError("Capability argument draft exceeds its schema limit.")


def default_model_adapter() -> ExistingLLMAdapter:
    return ExistingLLMAdapter()
