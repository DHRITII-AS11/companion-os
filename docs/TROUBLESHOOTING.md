# Companion OS Troubleshooting

This guide covers common local-development and deployment failures. Never paste API tokens, OAuth credentials, payment secrets, database URLs with passwords or uploaded private files into logs or support messages.

## Backend startup and database

### Backend exits before serving requests
- Activate the backend virtual environment and install the exact CI lock with `pip install -r requirements-lock.txt`.
- Run `python -m compileall -q app` from `backend/`.
- Check that `.env` contains valid settings and that the selected database is reachable.
- Read the first application traceback; do not suppress migration or configuration errors.

### `/health` succeeds but `/ready` fails
- `/health` is liveness only; it does not prove database readiness.
- Check database connectivity and run `alembic upgrade head` from `backend/`.
- Confirm the deployed code and database use the same migration head.
- Do not route production traffic until `/ready` returns HTTP 200.

### SQLite foreign-key or migration failures
- Ensure the SQLite database file is writable and not concurrently held by another process.
- Back up the file before schema changes.
- Use the Alembic chain for upgrades; production startup must not be replaced with ad-hoc `create_all`.
- Run `PYTHONPATH=. python -m pytest -q tests/test_schema_migrations.py tests/test_daily_os_migrations.py`.

## Authentication and API

### HTTP 401: authentication required or invalid token
- Use the principal bearer token, not the master `API_TOKEN`, on ordinary staging/production API routes.
- Confirm the token has not expired, been revoked by logout/rotation, or been issued for an inactive principal.
- Check that `PRINCIPAL_TOKEN_SECRET` is at least 32 characters and distinct from `API_TOKEN`.
- In local development/test only, the reserved local principal can be used without a bearer token when `API_TOKEN` is unset.

### HTTP 403 on provisioning or token rotation
- These operations require the master `API_TOKEN` in the Authorization header.
- The master credential is not a browser session token and must not be stored as the normal frontend bearer token.

### Browser reports CORS or connection errors
- Set `VITE_API_BASE_URL` to the reachable backend origin.
- Add the exact frontend origin to `CORS_ORIGINS`; do not use a wildcard in production.
- Check `TRUSTED_HOSTS`, reverse-proxy forwarded headers and HTTPS configuration.
- Inspect the response `X-Request-ID` and correlate it with backend logs.

### HTTP 413 on uploads
- Check the request type and its configured `MAX_REQUEST_BYTES`, `MAX_UPLOAD_BYTES` or `MAX_MEDIA_UPLOAD_BYTES` limit.
- Reduce the upload size or deliberately adjust the bounded server-side limit; never disable request-size enforcement.

## Integrations and optional runtimes

### OAuth callback reports invalid or expired state
- Restart the connection from the Companion OS integration panel; OAuth state is short-lived and one-time.
- Verify the provider callback URL exactly matches the registered HTTPS URL.
- Ensure `OAUTH_STATE_SECRET` and `TOKEN_ENCRYPTION_KEY` are configured on the backend.
- Revoke remote provider grants in the provider account settings when disconnecting or rotating credentials.

### Razorpay signature or webhook verification fails
- Verify that the test/live key set and webhook secret belong to the same Razorpay environment.
- Confirm the configured webhook URL is `/api/v1/payments/razorpay/webhook`.
- Preserve the raw request body and signature header; do not manually rewrite or reserialize webhook JSON before verification.
- Replay the provider event only through its supported dashboard/test tooling; event IDs are idempotency keys.

### Code runner reports sandbox unavailable
- Confirm Docker is installed and the backend can access its daemon.
- Pull the documented Python, GCC and Node images before running challenges.
- The runner intentionally fails closed when Docker or the pinned image is missing; there is no host-execution fallback.

### OCR reports unavailable
- Install `requirements-knowledge.txt` or the generated backend lock, plus the Tesseract system binary and required language data.
- Verify `tesseract --version` in the same runtime environment as FastAPI.
- Missing Tesseract returns an explicit unavailable response; page, pixel and time limits are deliberate safety controls.

### Voice, Blender or media generation is unavailable
- Browser speech support varies by browser and OS; test microphone permission and secure-context requirements.
- Blender, FFmpeg, Piper/eSpeak and Montreal Forced Aligner are optional external runtimes. Confirm their executable paths and model assets.
- The procedural avatar and browser speech fallbacks are not equivalent to a bespoke Blender asset or phoneme-accurate alignment.

## Dependency and frontend issues

### `npm ci` fails
- Confirm `frontend/package.json` and `frontend/package-lock.json` are from the same commit.
- Use Node.js 22 and a supported npm version; do not run `npm install` to mutate the lock during routine setup.
- If dependency declarations change, regenerate and review the lockfile before committing.

### Frontend build succeeds but page is blank
- Check the browser console for module/runtime errors.
- Confirm the frontend preview/dev server is reachable and `VITE_API_BASE_URL` points to the backend.
- Check CORS and API readiness; inspect the request ID for failed API calls.

## Recovery and incident handling

- For suspected principal-token compromise, revoke the principal sessions with the authenticated logout flow and rotate a new token using the master provisioning credential.
- For exposed provider credentials, revoke/rotate them at the provider and update backend environment configuration.
- For database recovery, use the PostgreSQL scripts in `scripts/` with protected libpq credentials. Restore only into an isolated target first; restore is destructive to matching objects.
- A backup file is not proof of recoverability. Perform and record a restore drill before production release.
- Keep incident logs and audit metadata; do not record credentials, request bodies or private learner content.

## Useful verification commands

```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
bash ../scripts/backup-postgres.sh --help  # inspect script usage before operating
```

```bash
cd frontend
npm ci
npm run build
npm run test:e2e
```
