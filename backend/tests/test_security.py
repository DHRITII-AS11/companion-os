import pytest
from app.config import Settings
from app.security import validate_production_settings


def valid_production_settings(**overrides):
    values={
        "environment":"production",
        "api_token":"A"*48,
        "cors_origins":"https://app.example.com",
        "trusted_hosts":"app.example.com,api.example.com",
        "database_url":"postgresql://user:pass@db.example.com/companion?sslmode=require",
        "max_request_bytes":1048576,
        "rate_limit_requests":120,
        "rate_limit_window_seconds":60,
        "scheduler_interval_seconds":60,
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
