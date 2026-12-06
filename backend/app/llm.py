"""Optional OpenAI-compatible structured-output adapter. No provider is called unless configured."""
from __future__ import annotations
import json
from urllib.parse import urlparse
import httpx
from app.config import settings

class ModelProviderError(RuntimeError):
    pass

def model_is_configured() -> bool:
    return bool(settings.ai_api_key and settings.ai_model and settings.ai_base_url)

def complete_json(system_prompt: str, user_prompt: str, *, max_tokens: int = 900) -> dict:
    if not model_is_configured():
        raise ModelProviderError("AI_API_KEY, AI_MODEL and AI_BASE_URL must be configured.")
    parsed = urlparse(settings.ai_base_url)
    local_host = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local_host):
        raise ModelProviderError("AI_BASE_URL must use HTTPS except for a local development provider.")
    endpoint = settings.ai_base_url.rstrip("/") + "/chat/completions"
    try:
        response = httpx.post(endpoint, headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
            json={"model": settings.ai_model, "temperature": 0.2, "max_tokens": max_tokens,
                  "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]},
            timeout=httpx.Timeout(45.0, connect=8.0), follow_redirects=False)
        response.raise_for_status()
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        if not isinstance(content, str) or len(content) > 16000:
            raise ModelProviderError("Model returned an empty or oversized structured response.")
        parsed_content = json.loads(content)
        if not isinstance(parsed_content, dict):
            raise ModelProviderError("Model response must be a JSON object.")
        return parsed_content
    except ModelProviderError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelProviderError(f"Configured model request failed: {type(exc).__name__}.") from exc


def complete_vision_json(system_prompt: str, user_prompt: str, mime_type: str, image_bytes: bytes,
                         *, extra_images: list[bytes] | None = None, max_tokens: int = 1400) -> dict:
    """Call a configured OpenAI-compatible vision model with bounded image evidence."""
    if not model_is_configured():
        raise ModelProviderError("AI provider is not configured.")
    parsed = urlparse(settings.ai_base_url)
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}):
        raise ModelProviderError("AI_BASE_URL must use HTTPS except for local development.")
    def part(raw: bytes):
        import base64
        return {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{base64.b64encode(raw).decode('ascii')}", "detail": "high"}}
    content = [{"type": "text", "text": user_prompt}, part(image_bytes)]
    content.extend(part(item) for item in (extra_images or [])[:5])
    try:
        response = httpx.post(settings.ai_base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {settings.ai_api_key}", "Content-Type": "application/json"},
            json={"model": settings.ai_model, "temperature": 0.1, "max_tokens": max_tokens,
                  "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": content}]},
            timeout=httpx.Timeout(90.0, connect=8.0), follow_redirects=False)
        response.raise_for_status()
        parsed_content = json.loads(response.json()["choices"][0]["message"]["content"])
        if not isinstance(parsed_content, dict):
            raise ModelProviderError("Vision model must return a JSON object.")
        return parsed_content
    except ModelProviderError:
        raise
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        raise ModelProviderError(f"Configured vision request failed: {type(exc).__name__}.") from exc
