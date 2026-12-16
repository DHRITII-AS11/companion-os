"""Optional local bearer-token guard and credential-field rejection."""
import hmac
import re
import time
from collections import defaultdict, deque
from threading import Lock
from fastapi import Depends, Header, HTTPException, Request
import base64
import binascii
import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.db import get_db, SessionLocal
from app.models import UserIdentity, RateLimitBucket
from app.config import settings

def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def issue_principal_token(user_id: str, *, now: int | None = None, ttl_seconds: int | None = None, token_version: int = 0) -> str:
    secret = settings.principal_token_secret
    if len(secret) < 32:
        raise RuntimeError("PRINCIPAL_TOKEN_SECRET must contain at least 32 characters")
    issued = int(time.time() if now is None else now)
    ttl = settings.principal_token_ttl_seconds if ttl_seconds is None else ttl_seconds
    if not 60 <= ttl <= 2_592_000:
        raise ValueError("Principal token TTL must be between 60 seconds and 30 days")
    header = _b64encode(json.dumps({"alg": "HS256", "typ": "COS"}, separators=(",", ":"), sort_keys=True).encode())
    payload = _b64encode(json.dumps({"sub": user_id, "ver": int(token_version), "iat": issued, "nbf": issued, "exp": issued + ttl, "iss": "companion-os", "aud": "companion-os-api"}, separators=(",", ":"), sort_keys=True).encode())
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64encode(signature)}"


def verify_principal_token(token: str, *, now: int | None = None) -> dict:
    if len(settings.principal_token_secret) < 32:
        raise HTTPException(status_code=503, detail="Principal authentication is not configured")
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        expected = hmac.new(settings.principal_token_secret.encode(), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(signature_part)):
            raise ValueError("Invalid signature")
        header = json.loads(_b64decode(header_part))
        claims = json.loads(_b64decode(payload_part))
        if "ver" in claims and (type(claims["ver"]) is not int or claims["ver"] < 0):
            raise ValueError("Invalid token version")
        current = int(time.time() if now is None else now)
        if header != {"alg": "HS256", "typ": "COS"}:
            raise ValueError("Unsupported token header")
        if claims.get("iss") != "companion-os" or claims.get("aud") != "companion-os-api":
            raise ValueError("Invalid issuer or audience")
        if not isinstance(claims.get("sub"), str) or not claims["sub"] or len(claims["sub"]) > 64:
            raise ValueError("Invalid subject")
        if any(type(claims.get(key)) is not int for key in ("iat", "nbf", "exp")):
            raise ValueError("Invalid temporal claims")
        if (
            claims["iat"] > current + 30
            or claims["nbf"] > current
            or claims["exp"] <= current
            or claims["exp"] <= claims["iat"]
            or claims["exp"] - claims["iat"] > 2_592_000
            or claims["nbf"] < claims["iat"] - 30
            or claims["nbf"] >= claims["exp"]
        ):
            raise ValueError("Expired, overlong or not-yet-valid token")
        return claims
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError, binascii.Error) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired bearer token") from exc


def require_local_access(request: Request, authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if settings.api_token and len(settings.api_token) < 32:
        raise HTTPException(status_code=503, detail="API_TOKEN must contain at least 32 characters")
    if settings.api_token and len(settings.principal_token_secret) >= 32 and hmac.compare_digest(settings.api_token, settings.principal_token_secret):
        raise HTTPException(status_code=503, detail="API_TOKEN and PRINCIPAL_TOKEN_SECRET must be distinct")
    token_claims = None
    if not authorization and not settings.api_token and settings.environment.lower() in {"development", "test"}:
        principal_id = "local"
    elif not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    else:
        credential = authorization[7:]
        if settings.api_token and hmac.compare_digest(credential, settings.api_token):
            if settings.environment.lower() not in {"development", "test"}:
                raise HTTPException(
                    status_code=401,
                    detail="Master API_TOKEN is restricted to provisioning and token rotation; use a principal access token.",
                )
            principal_id = "local"
        else:
            if len(settings.principal_token_secret) < 32:
                raise HTTPException(status_code=503, detail="Principal authentication is not configured")
            token_claims = verify_principal_token(credential)
            principal_id = token_claims["sub"]
    identity = db.scalar(select(UserIdentity).where(UserIdentity.id == principal_id, UserIdentity.is_active.is_(True)))
    if identity is None:
        raise HTTPException(status_code=401, detail="Principal is inactive or unknown")
    if token_claims is not None and token_claims.get("ver", 0) != identity.token_version:
        raise HTTPException(status_code=401, detail="Session has been revoked. Authenticate again.")
    # The same request-scoped SQLAlchemy session is shared by FastAPI dependencies.
    # This context drives ORM-level Resource read filtering and automatic ownership.
    db.info["principal_id"] = identity.id
    request.state.principal_id = identity.id
    return {"user_id": identity.id, "handle": identity.handle, "display_name": identity.display_name, "legacy_local": identity.id == "local"}

def reject_secret_fields(value):
    """Reject credentials recursively, including common camelCase and provider-prefixed keys."""
    exact = {"password", "passwd", "pwd", "token", "bearer", "jwt", "authorization",
             "cookie", "sessioncookie", "apikey", "accesstoken", "refreshtoken",
             "idtoken", "clientsecret", "secret", "credential", "credentials",
             "privatekey", "signingkey", "encryptionkey"}
    suffixes = ("password", "passwd", "secret", "credential", "token", "apikey",
                "accesstoken", "refreshtoken", "idtoken", "privatekey",
                "signingkey", "encryptionkey", "sessioncookie")
    if isinstance(value, dict):
        for key, nested in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", str(key).casefold())
            if normalized in exact or normalized.endswith(suffixes) or normalized.startswith(("secret", "privatekey")):
                raise HTTPException(status_code=422, detail=f"Sensitive field '{key}' must not be stored in resource payloads")
            reject_secret_fields(nested)
    elif isinstance(value, list):
        for nested in value:
            reject_secret_fields(nested)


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
    if len(settings.principal_token_secret) < 32 or hmac.compare_digest(settings.principal_token_secret, settings.api_token):
        raise RuntimeError("Production requires a distinct PRINCIPAL_TOKEN_SECRET with at least 32 characters.")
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
    upload_bytes = getattr(settings, "max_upload_bytes", 0)
    if not (16384 <= upload_bytes <= 52_428_800):
        raise RuntimeError("Production MAX_UPLOAD_BYTES must be between 16 KB and 50 MB.")
    guest_ttl = getattr(settings, "guest_trial_ttl_seconds", 7200)
    guest_retention = getattr(settings, "guest_trial_retention_days", 7)
    guest_interactions = getattr(settings, "guest_trial_interaction_limit", 20)
    guest_start_limit = getattr(settings, "guest_trial_start_limit", 5)
    guest_start_window = getattr(settings, "guest_trial_start_window_seconds", 3600)
    if not (300 <= guest_ttl <= 86400):
        raise RuntimeError("Production GUEST_TRIAL_TTL_SECONDS must be between 5 minutes and 24 hours.")
    if not (1 <= guest_retention <= 30):
        raise RuntimeError("Production GUEST_TRIAL_RETENTION_DAYS must be between 1 and 30 days.")
    if not (1 <= guest_interactions <= 500):
        raise RuntimeError("Production GUEST_TRIAL_INTERACTION_LIMIT must be between 1 and 500.")
    if not (1 <= guest_start_limit <= 100 and 60 <= guest_start_window <= 86400):
        raise RuntimeError("Production guest trial creation rate limits are outside supported safe ranges.")
    token_ttl = getattr(settings, "principal_token_ttl_seconds", 0)
    if not (60 <= token_ttl <= 2_592_000):
        raise RuntimeError("Production PRINCIPAL_TOKEN_TTL_SECONDS must be between 60 seconds and 30 days.")
    media_upload_bytes = getattr(settings, "max_media_upload_bytes", 268_435_456)
    if not (16_777_216 <= media_upload_bytes <= 536_870_912):
        raise RuntimeError("Production MAX_MEDIA_UPLOAD_BYTES must be between 16 MB and 512 MB.")
    rate_limit_requests=getattr(settings,"rate_limit_requests",0); rate_limit_window_seconds=getattr(settings,"rate_limit_window_seconds",0)
    if not (10 <= rate_limit_requests <= 10000 and 10 <= rate_limit_window_seconds <= 3600):
        raise RuntimeError("Production rate-limit settings are outside the supported safe range.")
    if not getattr(settings, "scheduler_enabled", False):
        raise RuntimeError("Production requires SCHEDULER_ENABLED=true for proactive workflows and maintenance.")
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


def consume_shared_rate_limit(client_key: str, limit: int, window_seconds: int, now: float | None = None) -> bool:
    """Atomically consume a fixed-window counter shared by all app workers via the database."""
    current = time.time() if now is None else now
    window_start_epoch = int(current // window_seconds) * window_seconds
    window_start = datetime.fromtimestamp(window_start_epoch, timezone.utc)
    bucket_key = hashlib.sha256(f"{client_key}:{window_start_epoch}".encode()).hexdigest()
    with SessionLocal() as db:
        changed = db.execute(
            update(RateLimitBucket)
            .where(RateLimitBucket.bucket_key == bucket_key)
            .values(request_count=RateLimitBucket.request_count + 1)
        ).rowcount
        if changed:
            count = db.scalar(select(RateLimitBucket.request_count).where(RateLimitBucket.bucket_key == bucket_key))
            db.commit()
            return int(count or 0) <= limit
        db.add(RateLimitBucket(bucket_key=bucket_key, request_count=1, window_started_at=window_start))
        try:
            db.commit()
            return True
        except IntegrityError:
            # Another worker created the same bucket concurrently. Retry as an
            # atomic increment rather than allowing both first requests through.
            db.rollback()
            db.execute(
                update(RateLimitBucket)
                .where(RateLimitBucket.bucket_key == bucket_key)
                .values(request_count=RateLimitBucket.request_count + 1)
            )
            count = db.scalar(select(RateLimitBucket.request_count).where(RateLimitBucket.bucket_key == bucket_key))
            db.commit()
            return int(count or 0) <= limit

