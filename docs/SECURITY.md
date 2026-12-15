# Companion OS Security and Production Configuration

## Authentication and principal scope

- Protected API routes resolve an active principal and attach that identity to the request-scoped database session. Private ORM records are filtered and writes are ownership-checked in that principal context.
- Local development/test mode can use the reserved `local` principal without a bearer token only when `API_TOKEN` is unset.
- `API_TOKEN` is the master provisioning/recovery credential. It is required in production and is used by `POST /api/v1/auth/principals` and `POST /api/v1/auth/tokens/rotate`.
- `PRINCIPAL_TOKEN_SECRET` is a separate signing secret. Production requires it to be at least 32 characters and distinct from `API_TOKEN`.
- Provisioned principals receive signed, expiring bearer tokens. `GET /api/v1/auth/me` reports the current non-secret identity. `POST /api/v1/auth/logout` increments the principal token version and revokes all previously issued tokens for that principal.
- The reserved `local` principal is seeded for the personal workspace. The master `API_TOKEN` is accepted as a legacy local session only in `development` and `test`; staging and production reject it on ordinary user routes. Provisioning and token rotation are the only master-credential operations. To issue/rotate the local principal's production session, use the master credential through the token-rotation endpoint. The API and principal-signing secrets must be distinct. Do not store the master credential as a normal browser session token.
- The product is a personal growth OS, not a general-purpose multi-user SaaS. Principal isolation is a backend security boundary, not a claim of real-time collaboration or a complete public tenant-management product. Every new private domain record still requires ownership and cross-principal verification.

## Database SQL and session security

- Principal-scoped sessions accept ORM-mapped SQLAlchemy statements only. The `do_orm_execute` guard rejects `text()`, SQLAlchemy Core table/column statements, and other non-ORM statements before execution. This prevents request code from bypassing `with_loader_criteria` ownership filters with a hand-written query or Core DML.
- ORM bulk `UPDATE`/`DELETE` statements remain supported because tenant criteria are injected centrally; regression tests verify they cannot mutate another principal's rows.
- Application routes must not use `Session.connection()`, direct DBAPI cursors, `engine.connect()`, `exec_driver_sql()`, or textual SQL to access tenant data. The only runtime exception is `app/security_ops.py` readiness: it opens a standalone read-only connection and executes fixed literal probes (`SELECT 1` and the Alembic version lookup). These probes do not read tenant records or accept request-supplied SQL.
- Alembic migration SQL is a separate trusted schema-management boundary. The SQLite engine's connect hook issues only the fixed `PRAGMA foreign_keys=ON` statement to enable referential integrity. The sandbox's SQLite connection is a separate isolated teaching database, not the application database.
- Unscoped `SessionLocal` use is privileged application infrastructure, not a route-level data-access pattern. It is limited to shared rate-limit counters, scheduler/startup maintenance and per-principal worker contexts, reviewer operations protected by the reviewer authorization gate, and media-job workers that explicitly attach the job owner. Any new unscoped session must document its purpose and either set `principal_id` or be reviewed as an explicit cross-principal operation.
- Run the SQL/session security regression suite with `pytest backend/tests/test_session_sql_security.py backend/tests/test_resource_principal_isolation.py` from the repository root (or `pytest tests/test_session_sql_security.py tests/test_resource_principal_isolation.py` from `backend/`).

## Production configuration

Production startup fails closed unless the required settings are safe:

```env
ENVIRONMENT=production
API_TOKEN=<random-secret-at-least-32-characters>
PRINCIPAL_TOKEN_SECRET=<different-random-secret-at-least-32-characters>
PRINCIPAL_TOKEN_TTL_SECONDS=86400
CORS_ORIGINS=https://app.example.com
TRUSTED_HOSTS=app.example.com,api.example.com
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/companion_os?sslmode=require
SCHEDULER_ENABLED=true
SCHEDULER_INTERVAL_SECONDS=60
MAX_REQUEST_BYTES=1048576
MAX_UPLOAD_BYTES=12582912
MAX_MEDIA_UPLOAD_BYTES=268435456
RATE_LIMIT_REQUESTS=120
RATE_LIMIT_WINDOW_SECONDS=60
```

Production also requires PostgreSQL with TLS, explicit HTTPS CORS origins, explicit trusted hosts, bounded upload/request/rate-limit/scheduler settings, and a valid token TTL. Configure only the external providers that will actually be enabled.

### OAuth and AI providers

For GitHub, Google, LinkedIn or Meta OAuth, configure the matching client ID/secret and HTTPS redirect URI, a 32+ character `OAUTH_STATE_SECRET`, a valid Fernet `TOKEN_ENCRYPTION_KEY`, and the HTTPS frontend success URL. OAuth state is signed, expires and is one-time; provider tokens are encrypted at rest. Provider app approval and scopes remain external prerequisites.

If Razorpay is enabled, configure all three `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET`. Verify orders, subscriptions, cancellations, refunds and duplicate webhook delivery in test mode before live processing.

If model assistance is enabled, configure `AI_API_KEY`, `AI_MODEL` and an HTTPS `AI_BASE_URL`. Model output remains advisory and must not be treated as assessment or certification evidence.

Generate a Fernet key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Request, browser and execution safeguards

- Streamed request-size middleware counts chunked bodies and rejects oversized/malformed content lengths. Media uploads use a separate bounded limit.
- Responses include `nosniff`, frame denial, strict referrer policy, permissions policy, same-site resource policy, no-store cache headers and production HSTS.
- Production request throttling uses database-backed fixed-window counters shared across application workers. Protected requests fail closed if the shared limiter cannot operate.
- Mutation audit records contain principal, request ID, method, route, response status and a hashed client fingerprint; they do not store request bodies or credentials.
- Code execution is Docker-gated, with no host fallback. Container security settings and runtime behavior still require real target-machine validation.
- Generic resource payloads reject credential-like fields. Provider credentials belong in environment variables or encrypted integration storage, never in ordinary resource payloads, browser bundles, logs or source control.

When running behind a TLS reverse proxy, configure Uvicorn `--proxy-headers` and set `--forwarded-allow-ips` to the exact trusted proxy addresses. Never trust arbitrary forwarded headers from the public internet. HTTPS redirect middleware assumes the proxy forwards the original HTTPS scheme correctly.

## Recovery and operational controls

- `GET /health` is liveness; `GET /ready` checks database connectivity and Alembic head alignment.
- PostgreSQL backup and restore scripts are in `scripts/`. Store encrypted backups off-host, restrict access and perform a restore drill against an isolated database before release.
- If a principal token is compromised, revoke it through authenticated logout and issue a replacement using the master token rotation endpoint. Rotate compromised provider credentials at the provider.
- The audit trail is application metadata, not a tamper-proof external SIEM. Database-backed rate limiting is not a WAF or DDoS mitigation service.
- Notification delivery is durable in-app delivery; external push/email/SMS is not implemented.
- This project has not undergone an independent penetration test or formal security certification. External security review, backup restoration, monitoring/alerting, proxy validation and provider verification remain release gates.
- There is no Android/mobile client in this repository at present. Android authentication acceptance must remain marked not applicable/blocked until a mobile client and its build/test pipeline are added; do not infer mobile security coverage from the browser tests.

## OAuth and media-upload safeguards

- GitHub, Google, LinkedIn and Meta OAuth state is signed, one-time and expiry-checked. Tokens are encrypted at rest using Fernet.
- YouTube media uploads use a separate bounded request-size limit, accepted MIME types, byte-signature checks and an allowlisted resumable-upload host.
- Instagram publishing accepts only public HTTPS media URLs and rejects embedded credentials, private IP literals and local/private hostnames before asking Meta to fetch the asset.


### Credential rotation runbook

Perform rotation as a controlled maintenance operation; never paste credentials into issues, pull requests, chat, logs or repository files.

1. **Inventory and classify:** identify whether the credential is the master `API_TOKEN`, principal signing secret, OAuth-state secret, token-encryption key, AI provider key, payment secret or a provider OAuth client secret. Record affected services and owners, not secret values.
2. **Prepare replacement:** generate a high-entropy replacement in the deployment secret manager. Keep master and principal-signing secrets distinct. Validate production settings in a staging deployment first.
3. **Plan session impact:** changing `PRINCIPAL_TOKEN_SECRET` invalidates every previously issued principal token. Schedule re-authentication and communicate the session reset. Do not assume existing sessions survive a signing-key change.
4. **Rotate the master token:** deploy the replacement `API_TOKEN` to the trusted control plane, verify provisioning and token-rotation operations, then revoke the old value in the secret manager. The master token is not a normal user session.
5. **Rotate provider credentials at source:** replace OAuth client secrets, AI keys and payment secrets in the provider console first where supported; update the deployment secret store, redeploy, and verify a minimal test-mode connection/webhook round-trip. Revoke the old provider credential after verification.
6. **Encryption-key caution:** changing `TOKEN_ENCRYPTION_KEY` without a planned re-encryption migration can make stored provider tokens unreadable. Do not rotate it as a simple environment-variable swap; first implement and test dual-key decrypt/re-encrypt migration and rollback.
7. **Verify and audit:** check `/ready`, authenticated browser and Android flows, provider reconnect, webhook signatures, security audit events and the master-only `GET /api/v1/security/operations` snapshot. Confirm the old credential no longer works.
8. **Incident response:** if compromise is suspected, revoke affected principal sessions/provider grants immediately, preserve audit evidence, rotate dependent secrets, and document scope and recovery. Provider-side OAuth grants must be revoked at the provider; deleting local credentials alone is insufficient.

The application currently supports version-based principal session revocation and master-authorized principal token reissuance. It does not yet provide transparent signing-key overlap or encryption-key rotation; those are explicit implementation gates, not operator shortcuts.
