"""Optional local bearer-token guard and credential-field rejection."""
import hmac
import re
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import Depends, Header, HTTPException\nimport base64\nimport hashlib\nimport json\nfrom datetime import datetime, timezone\nfrom sqlalchemy import select\nfrom sqlalchemy.orm import Session\nfrom app.db import get_db\nfrom app.models import UserIdentity
from app.config import settings

def require_local_access(authorization: str | None = Header(default=None)):
    if not settings.api_token: return True
    if not authorization or not hmac.compare_digest(authorization, f"Bearer {settings.api_token}"):
        raise HTTPException(status_code=401, detail="Authentication required")
    return True

def reject_secret_fields(value):
    forbidden={"password","access_token","refresh_token","client_secret","api_key","secret"}
    if isinstance(value,dict):
        for key,nested in value.items():
            if key.lower() in forbidden: raise HTTPException(status_code=422,detail=f"Sensitive field '{key}' must not be stored in resource payloads")
            reject_secret_fields(nested)
    elif isinstance(value,list):
        for nested in value: reject_secret_fields(nested)


class SlidingWindowRateLimiter:
    """Process-local abuse guard. Production multi-worker deployments need a shared store."""
    def __init__(self, limit: int = 120, window_seconds: int = 60):
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        current = time.monotonic() if now is None else now
        cutoff = current - self.window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(current)
            return True

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


def validate_production_settings(settings) -> None:
    """Fail closed for unsafe production configuration, without affecting local development."""
    if settings.environment.lower() != "production":
        return
    if len(settings.api_token) < 32:
        raise RuntimeError("Production requires API_TOKEN with at least 32 characters.")
    if "*" in settings.allowed_origins or not settings.allowed_origins:
        raise RuntimeError("Production CORS_ORIGINS must explicitly list trusted origins.")
    if any(not origin.startswith("https://") for origin in settings.allowed_origins):
        raise RuntimeError("Production CORS origins must use HTTPS.")
    if settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production requires a managed database; SQLite is for local use only.")
    allowed_hosts=getattr(settings,"allowed_hosts",[])
    if not allowed_hosts or "*" in allowed_hosts or any(host in {"localhost", "127.0.0.1", "0.0.0.0"} for host in allowed_hosts):
        raise RuntimeError("Production TRUSTED_HOSTS must explicitly list public hostnames; wildcards and loopback hosts are forbidden.")
    if not settings.database_url.startswith(("postgresql://", "postgresql+psycopg://", "postgresql+psycopg2://")):
        raise RuntimeError("Production DATABASE_URL must use PostgreSQL.")
    if not any(marker in settings.database_url.lower() for marker in ("sslmode=require", "sslmode=verify-ca", "sslmode=verify-full", "ssl=true")):
        raise RuntimeError("Production PostgreSQL DATABASE_URL must explicitly require TLS (sslmode=require or stronger).")
    max_request_bytes=getattr(settings,"max_request_bytes",0)
    if not (max_request_bytes >= 16384 and max_request_bytes <= 10_485_760):
        raise RuntimeError("Production MAX_REQUEST_BYTES must be between 16 KB and 10 MB.")
    media_upload_bytes = getattr(settings, "max_media_upload_bytes", 268_435_456)
    if not (16_777_216 <= media_upload_bytes <= 536_870_912):
        raise RuntimeError("Production MAX_MEDIA_UPLOAD_BYTES must be between 16 MB and 512 MB.")
    rate_limit_requests=getattr(settings,"rate_limit_requests",0); rate_limit_window_seconds=getattr(settings,"rate_limit_window_seconds",0)
    if not (10 <= rate_limit_requests <= 10000 and 10 <= rate_limit_window_seconds <= 3600):
        raise RuntimeError("Production rate-limit settings are outside the supported safe range.")
    scheduler_interval_seconds=getattr(settings,"scheduler_interval_seconds",0)
    if not (30 <= scheduler_interval_seconds <= 3600):
        raise RuntimeError("Production scheduler interval must be between 30 and 3600 seconds.")
    github_configured=any((settings.github_client_id,settings.github_client_secret))
    if github_configured:
        if not settings.github_client_id or not settings.github_client_secret or len(settings.oauth_state_secret) < 32:
            raise RuntimeError("GitHub OAuth requires client ID, client secret and a 32-character OAUTH_STATE_SECRET.")
        if not settings.github_redirect_uri.startswith("https://") or not settings.github_success_url.startswith("https://"):
            raise RuntimeError("Production GitHub OAuth redirect and success URLs must use HTTPS.")
        if not settings.token_encryption_key:
            raise RuntimeError("GitHub OAuth requires TOKEN_ENCRYPTION_KEY for credential storage.")
    social_providers = [
        ("Google OAuth", getattr(settings, "google_client_id", ""), getattr(settings, "google_client_secret", ""), getattr(settings, "google_redirect_uri", "")),
        ("LinkedIn OAuth", getattr(settings, "linkedin_client_id", ""), getattr(settings, "linkedin_client_secret", ""), getattr(settings, "linkedin_redirect_uri", "")),
        ("Meta/Instagram OAuth", getattr(settings, "meta_client_id", ""), getattr(settings, "meta_client_secret", ""), getattr(settings, "meta_redirect_uri", "")),
    ]
    social_configured = any(client_id or client_secret for _name, client_id, client_secret, _redirect in social_providers)
    if social_configured:
        if len(settings.oauth_state_secret) < 32:
            raise RuntimeError("Social OAuth requires a 32-character OAUTH_STATE_SECRET.")
        if not settings.token_encryption_key:
            raise RuntimeError("Social OAuth requires TOKEN_ENCRYPTION_KEY for credential storage.")
        if not getattr(settings, "social_success_url", "").startswith("https://"):
            raise RuntimeError("Production SOCIAL_SUCCESS_URL must use HTTPS.")
        for label, client_id, client_secret, redirect_uri in social_providers:
            if bool(client_id) != bool(client_secret):
                raise RuntimeError(f"{label} requires both client ID and client secret.")
            if client_id and not redirect_uri.startswith("https://"):
                raise RuntimeError(f"Production {label} redirect URI must use HTTPS.")
    meta_graph_version = getattr(settings, "meta_graph_version", "")
    if meta_graph_version and not __import__("re").fullmatch(r"v[0-9]+\.[0-9]+", meta_graph_version):
        raise RuntimeError("META_GRAPH_VERSION must use the documented vNN.N format.")
    razorpay_configured=any((settings.razorpay_key_id,settings.razorpay_key_secret,settings.razorpay_webhook_secret))
    if razorpay_configured and not all((settings.razorpay_key_id,settings.razorpay_key_secret,settings.razorpay_webhook_secret)):
        raise RuntimeError("Production Razorpay requires key ID, key secret and webhook secret.")
    ai_configured=any((settings.ai_api_key,settings.ai_model))
    if ai_configured:
        if not settings.ai_api_key or not settings.ai_model:
            raise RuntimeError("AI_API_KEY and AI_MODEL must be configured together.")
        if not settings.ai_base_url.startswith("https://"):
            raise RuntimeError("Production AI_BASE_URL must use HTTPS.")
    if settings.token_encryption_key:
        from cryptography.fernet import Fernet
        try:
            Fernet(settings.token_encryption_key.encode())
        except Exception as exc:
            raise RuntimeError("TOKEN_ENCRYPTION_KEY must be a valid Fernet key.") from exc
