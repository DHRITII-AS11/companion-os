"""Bounded OpenAI-compatible provider adapter with retry and response validation."""
from __future__ import annotations

import json
import time
from urllib.parse import urlparse

import httpx

from app.config import settings


class ModelProviderError(RuntimeError):
    """Safe provider failure; messages never contain credentials or response bodies."""


_RETRYABLE_STATUS = {408, 425, 429, 500, 502, 503, 504}
_MAX_RESPONSE_CHARS = 16_000
_MAX_COMPLETION_TOKENS = 4_096


def model_is_configured() -> bool:
    return bool(settings.ai_api_key and settings.ai_model and settings.ai_base_url)


def _endpoint() -> str:
    if not model_is_configured():
        raise ModelProviderError("AI_API_KEY, AI_MODEL and AI_BASE_URL must be configured.")
    parsed = urlparse(settings.ai_base_url)
    local_host = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local_host):
        raise ModelProviderError("AI_BASE_URL must use HTTPS except for a local development provider.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ModelProviderError("AI_BASE_URL must not contain credentials, query parameters or fragments.")
    return settings.ai_base_url.rstrip("/") + "/chat/completions"


def _completion_tokens(value: int) -> int:
    if type(value) is not int or value < 1:
        raise ModelProviderError("Completion token budget must be a positive integer.")
    return min(value, _MAX_COMPLETION_TOKENS)


def _request_json(messages: list[dict], *, max_tokens: int, timeout_seconds: float) -> dict:
    endpoint = _endpoint()
    body = {
        "model": settings.ai_model,
        "temperature": 0.2,
        "max_tokens": _completion_tokens(max_tokens),
        "response_format": {"type": "json_object"},
        "messages": messages,
    }
    last_error = None
    for attempt in range(3):
        try:
            response = httpx.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {settings.ai_api_key}",
                    "Content-Type": "application/json",
                },
                json=body,
                timeout=httpx.Timeout(timeout_seconds, connect=8.0),
                follow_redirects=False,
            )
            status_code = getattr(response, "status_code", 200)
            if status_code in _RETRYABLE_STATUS and attempt < 2:
                time.sleep(0.2 * (2 ** attempt))
                continue
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip() or len(content) > _MAX_RESPONSE_CHARS:
                raise ModelProviderError("Model returned an empty or oversized structured response.")
            parsed = json.loads(content)
            if not isinstance(parsed, dict):
                raise ModelProviderError("Model response must be a JSON object.")
            return parsed
        except ModelProviderError:
            raise
        except httpx.HTTPStatusError as exc:
            # Do not expose provider response bodies, URLs or request headers.
            raise ModelProviderError(f"Configured model request failed with HTTP {exc.response.status_code}.") from exc
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(0.2 * (2 ** attempt))
                continue
            break
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise ModelProviderError(f"Configured model returned an invalid response ({type(exc).__name__}).") from exc
    raise ModelProviderError(
        f"Configured model request failed after bounded retries ({type(last_error).__name__ if last_error else 'transient provider error'})."
    ) from last_error


def complete_json(system_prompt: str, user_prompt: str, *, max_tokens: int = 900) -> dict:
    return _request_json(
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        max_tokens=max_tokens,
        timeout_seconds=45.0,
    )


def complete_vision_json(
    system_prompt: str,
    user_prompt: str,
    mime_type: str,
    image_bytes: bytes,
    *,
    extra_images: list[bytes] | None = None,
    max_tokens: int = 1400,
) -> dict:
    """Call a configured vision model with bounded image evidence and safe retries."""
    import base64

    if not isinstance(image_bytes, bytes) or not image_bytes:
        raise ModelProviderError("Vision request requires a non-empty image.")
    if mime_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise ModelProviderError("Unsupported vision image type.")

    def part(raw: bytes) -> dict:
        if not isinstance(raw, bytes) or not raw or len(raw) > 8_000_000:
            raise ModelProviderError("Vision image is empty or exceeds the 8 MB limit.")
        return {
            "type": "image_url",
            "image_url": {
                "url": f"data:{mime_type};base64,{base64.b64encode(raw).decode('ascii')}",
                "detail": "high",
            },
        }

    content = [{"type": "text", "text": user_prompt}, part(image_bytes)]
    content.extend(part(item) for item in (extra_images or [])[:5])
    return _request_json(
        [{"role": "system", "content": system_prompt}, {"role": "user", "content": content}],
        max_tokens=max_tokens,
        timeout_seconds=90.0,
    )
