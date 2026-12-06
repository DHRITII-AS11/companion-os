import pytest
from app.config import Settings
from app.security import validate_production_settings


def valid_production_settings(**overrides):
    values={
        "environment":"production",
        "api_token":"A"*48,
        "principal_token_secret":"P"*48,
        "cors_origins":"https://app.example.com",
        "trusted_hosts":"app.example.com,api.example.com",
        "database_url":"postgresql://user:pass@db.example.com/companion?sslmode=require",
        "max_request_bytes":1048576,
        "rate_limit_requests":120,
        "rate_limit_window_seconds":60,
        "scheduler_interval_seconds":60,
        "scheduler_enabled":True,
    }
    values.update(overrides)
    return Settings(**values)


def test_production_security_configuration_accepts_explicit_secure_stack():
    validate_production_settings(valid_production_settings())


def test_production_rejects_short_api_token():
    with pytest.raises(RuntimeError,match="API_TOKEN"):
        validate_production_settings(valid_production_settings(api_token="short"))


def test_production_rejects_wildcard_or_insecure_origins_and_hosts():
    with pytest.raises(RuntimeError,match="CORS_ORIGINS"):
        validate_production_settings(valid_production_settings(cors_origins="*"))
    with pytest.raises(RuntimeError,match="TRUSTED_HOSTS"):
        validate_production_settings(valid_production_settings(trusted_hosts="*"))


def test_production_requires_postgres_tls_and_bounded_runtime_limits():
    with pytest.raises(RuntimeError,match="PostgreSQL"):
        validate_production_settings(valid_production_settings(database_url="postgresql://user:pass@db/companion"))
    with pytest.raises(RuntimeError,match="MAX_REQUEST_BYTES"):
        validate_production_settings(valid_production_settings(max_request_bytes=1024))


def test_production_requires_complete_github_and_payment_credentials():
    with pytest.raises(RuntimeError,match="GitHub OAuth"):
        validate_production_settings(valid_production_settings(github_client_id="client-id"))
    with pytest.raises(RuntimeError,match="Razorpay"):
        validate_production_settings(valid_production_settings(razorpay_key_id="key-id",razorpay_key_secret="secret"))


def test_production_requires_tls_for_oauth_redirects_and_ai_provider():
    from cryptography.fernet import Fernet
    key=Fernet.generate_key().decode()
    with pytest.raises(RuntimeError,match="HTTPS"):
        validate_production_settings(valid_production_settings(github_client_id="id",github_client_secret="secret",oauth_state_secret="S"*40,token_encryption_key=key,github_redirect_uri="http://localhost/callback",github_success_url="https://app.example.com"))
    with pytest.raises(RuntimeError,match="AI_API_KEY"):
        validate_production_settings(valid_production_settings(ai_api_key="key"))


@pytest.mark.anyio
async def test_streaming_request_size_limit_rejects_chunked_overflow():
    from app.middleware import RequestSizeLimitMiddleware
    sent=[]
    async def app(scope, receive, send):
        while True:
            message=await receive()
            if message["type"]=="http.request" and not message.get("more_body",False): break
        await send({"type":"http.response.start","status":200,"headers":[]})
        await send({"type":"http.response.body","body":b"ok"})
    chunks=iter([
        {"type":"http.request","body":b"1"*10000,"more_body":True},
        {"type":"http.request","body":b"2"*7000,"more_body":False},
    ])
    async def receive(): return next(chunks)
    async def send(message): sent.append(message)
    await RequestSizeLimitMiddleware(app,max_bytes=16384)({"type":"http","method":"POST","path":"/","headers":[]},receive,send)
    assert sent[0]["status"]==413


def test_production_requires_complete_social_oauth_credentials_and_https_redirects():
    from cryptography.fernet import Fernet
    key = Fernet.generate_key().decode()
    base = {"oauth_state_secret": "O" * 40, "token_encryption_key": key, "social_success_url": "https://app.example.com/?connected=1"}
    with pytest.raises(RuntimeError, match="Google OAuth"):
        validate_production_settings(valid_production_settings(**base, google_client_id="client-id"))
    with pytest.raises(RuntimeError, match="redirect URI must use HTTPS"):
        validate_production_settings(valid_production_settings(**base, google_client_id="client-id", google_client_secret="client-secret", google_redirect_uri="http://localhost/callback"))
    validate_production_settings(valid_production_settings(**base, google_client_id="client-id", google_client_secret="client-secret", google_redirect_uri="https://api.example.com/callback", meta_graph_version="v22.0"))


def test_production_rejects_malformed_meta_graph_version():
    with pytest.raises(RuntimeError, match="META_GRAPH_VERSION"):
        validate_production_settings(valid_production_settings(meta_graph_version="latest"))


def test_production_media_upload_limit_is_bounded():
    with pytest.raises(RuntimeError, match="MAX_MEDIA_UPLOAD_BYTES"):
        validate_production_settings(valid_production_settings(max_media_upload_bytes=8_000_000))
    validate_production_settings(valid_production_settings(max_media_upload_bytes=268_435_456))


def test_principal_tokens_are_signed_and_validate_claims(monkeypatch):
    from app import security
    monkeypatch.setattr(security.settings, "principal_token_secret", "S" * 48)
    token = security.issue_principal_token("user-123", now=1_800_000_000, ttl_seconds=600)
    claims = security.verify_principal_token(token, now=1_800_000_100)
    assert claims["sub"] == "user-123"
    assert claims["exp"] == 1_800_000_600


def test_principal_tokens_reject_tampering_expiry_and_future_issuance(monkeypatch):
    from app import security
    from fastapi import HTTPException
    monkeypatch.setattr(security.settings, "principal_token_secret", "S" * 48)
    token = security.issue_principal_token("user-123", now=1_800_000_000, ttl_seconds=600)
    parts = token.split(".")
    parts[1] = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
    with pytest.raises(HTTPException):
        security.verify_principal_token(".".join(parts), now=1_800_000_100)
    with pytest.raises(HTTPException):
        security.verify_principal_token(token, now=1_800_000_601)
    future = security.issue_principal_token("user-123", now=1_800_000_500, ttl_seconds=600)
    with pytest.raises(HTTPException):
        security.verify_principal_token(future, now=1_800_000_100)


def test_principal_token_issuer_rejects_weak_secret(monkeypatch):
    from app import security
    monkeypatch.setattr(security.settings, "principal_token_secret", "weak")
    with pytest.raises(RuntimeError, match="PRINCIPAL_TOKEN_SECRET"):
        security.issue_principal_token("user-123")



def test_production_requires_distinct_strong_principal_signing_secret():
    with pytest.raises(RuntimeError, match="PRINCIPAL_TOKEN_SECRET"):
        validate_production_settings(valid_production_settings(principal_token_secret="short"))
    with pytest.raises(RuntimeError, match="PRINCIPAL_TOKEN_SECRET"):
        validate_production_settings(valid_production_settings(principal_token_secret="A"*48))
    validate_production_settings(valid_production_settings(principal_token_secret="P"*48))


@pytest.mark.parametrize("payload", [
    {"apiKey": "provider-secret"},
    {"github_access_token": "provider-secret"},
    {"google_token": "provider-secret"},
    {"nested": {"private-key": "provider-secret"}},
    {"session_cookie": "session-secret"},
    {"authorization": "Bearer secret"},
])
def test_resource_payload_rejects_credential_aliases_recursively(payload):
    from fastapi import HTTPException
    from app.security import reject_secret_fields
    with pytest.raises(HTTPException) as error:
        reject_secret_fields(payload)
    assert error.value.status_code == 422


def test_production_rejects_unbounded_uploads_and_principal_token_lifetime():
    with pytest.raises(RuntimeError, match="MAX_UPLOAD_BYTES"):
        validate_production_settings(valid_production_settings(max_upload_bytes=100_000_000))
    with pytest.raises(RuntimeError, match="PRINCIPAL_TOKEN_TTL_SECONDS"):
        validate_production_settings(valid_production_settings(principal_token_ttl_seconds=60 * 60 * 24 * 31))


def test_production_requires_scheduler_for_proactive_workflows():
    with pytest.raises(RuntimeError, match="SCHEDULER_ENABLED"):
        validate_production_settings(valid_production_settings(scheduler_enabled=False))
