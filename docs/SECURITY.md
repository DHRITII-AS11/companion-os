# Companion OS Security and Production Configuration

## Security boundary

- All non-health API routes use the configured bearer token when `API_TOKEN` is set. Production startup fails unless the token is at least 32 characters.
- Production requires explicit HTTPS CORS origins, explicit public `TRUSTED_HOSTS`, HTTPS redirection, PostgreSQL with TLS, bounded request sizes, and bounded rate-limit/scheduler settings.
- `RequestSizeLimitMiddleware` counts streamed body bytes, including chunked requests; the HTTP boundary also rejects oversized or malformed `Content-Length` headers.
- Responses include `nosniff`, frame denial, strict referrer policy, permissions policy, same-site resource policy, no-store cache headers and production HSTS.
- Tool execution uses Docker isolation, no network, read-only root filesystem, non-root execution, dropped capabilities, resource limits and bounded output. There is no host execution fallback.
- GitHub OAuth state is signed; provider tokens are encrypted with Fernet before persistence. Payment webhooks are signature-verified and deduplicated.
- Secret-like keys are rejected from generic Resource payloads. Credentials belong in environment variables or encrypted integration storage, never in source control.

## Production environment

Set at minimum:

```env
ENVIRONMENT=production
API_TOKEN=<random-secret-at-least-32-characters>
CORS_ORIGINS=https://app.example.com
TRUSTED_HOSTS=app.example.com,api.example.com
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/companion_os?sslmode=require
MAX_REQUEST_BYTES=1048576
RATE_LIMIT_REQUESTS=120
RATE_LIMIT_WINDOW_SECONDS=60
SCHEDULER_INTERVAL_SECONDS=60
```

If GitHub OAuth is enabled, also set a client ID, client secret, HTTPS redirect/success URLs, `OAUTH_STATE_SECRET` (32+ characters), and a valid Fernet `TOKEN_ENCRYPTION_KEY`. If Razorpay is enabled, set all three key ID, key secret and webhook secret values. If model assistance is enabled, set both `AI_API_KEY` and `AI_MODEL`, and use an HTTPS `AI_BASE_URL`.

Generate a Fernet key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

When running behind a TLS reverse proxy, configure Uvicorn `--proxy-headers` and set `--forwarded-allow-ips` to the exact trusted proxy addresses. Never trust arbitrary forwarded headers from the public internet. HTTPS redirect middleware assumes the proxy forwards the original HTTPS scheme correctly.

## Operational limitations

- The rate limiter is process-local. Multi-worker/multi-instance deployments require a shared Redis-backed limiter before horizontal scaling.
- OAuth and payment functionality requires provider credentials, verified callback/webhook URLs and provider-side configuration.
- Use Alembic migrations, encrypted backups, least-privilege database credentials, log redaction and a managed secret store before production launch.
- This project has not undergone an independent penetration test or formal security certification.


## OAuth and media upload safeguards

- GitHub, Google, LinkedIn and Meta OAuth state is signed, one-time and expiry-checked. Tokens are encrypted at rest using Fernet; production validates complete configured credential pairs, HTTPS redirect URLs and encryption configuration.
- YouTube media uploads have a separate configurable request-size limit (256 MB default, bounded to 16–512 MB in production), accepted MIME types, byte-signature checks and an allowlisted resumable-upload host.
- Instagram publishing accepts only public HTTPS media URLs and rejects embedded credentials, private IP literals and local/private hostnames before asking Meta to fetch the asset.
