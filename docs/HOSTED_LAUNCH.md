# Companion OS — Hosted Launch

This repository includes a Render Blueprint for a hosted API and installable web app.

## What the Blueprint creates

- `companion-os-api`: FastAPI service, health-checked at `/ready`, with automatic deploys on commits. The Starter plan keeps the API continuously available instead of sleeping between requests.
- `companion-os-app`: static React/Vite frontend with SPA routing and automatic deploys.
- The API uses PostgreSQL; the database is intentionally supplied as a secret rather than created with an unreviewed billing choice.

## One-time operator setup

1. Push this branch/PR into the repository branch you intend to deploy, then open Render and create a **Blueprint** from the repository's `render.yaml`.
2. When Render prompts for `DATABASE_URL`, provide a production PostgreSQL URL in SQLAlchemy format:
   `postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require`.
   Use a managed PostgreSQL provider with TLS enabled. Do not use SQLite or a local database file.
3. Confirm the API service uses the Starter plan. This is a paid always-on service; review the current price in Render before confirming. The static frontend is configured on the free plan.
4. Confirm the generated values for `API_TOKEN`, `PRINCIPAL_TOKEN_SECRET`, `OAUTH_STATE_SECRET` and `TOKEN_ENCRYPTION_KEY`. Never copy them into the frontend or source control.
5. Wait for both services to deploy. Check:
   - `https://companion-os-api.onrender.com/health`
   - `https://companion-os-api.onrender.com/ready`
   - `https://companion-os-app.onrender.com`
6. In the frontend Settings, provision a principal using the master `API_TOKEN` once, then use the returned principal access token for normal use. Do not use the master token as a browser session token.
7. Verify a sign-in, a persisted record, reload, and sign-out before relying on the hosted instance.

## Install the desktop icon

After the HTTPS frontend is live:

1. Open `https://companion-os-app.onrender.com` in Chrome or Edge.
2. Use the browser's **Install Companion OS** option (or menu → Apps → Install this site as an app).
3. Pin the installed app to the Windows taskbar or Start menu, or create a desktop shortcut from the installed app entry.

The installed app opens the hosted platform; it does not start local backend/frontend processes. It requires an internet connection. The service worker caches only the app shell; API data and authenticated actions remain online.

## Continuous updates

Both Render services are configured for deploy-on-commit. Once the Blueprint is connected to the intended deployment branch, each accepted commit triggers a new build/deploy. Keep production deploys behind passing GitHub Actions checks and use pull requests for changes. Database schema upgrades run before the API starts; verify `/ready` after each release.

## Important release boundaries

- This Blueprint intentionally does not create a database or enable paid external services without operator approval. A TLS-enabled PostgreSQL URL is required at initial setup.
- The API Starter plan is paid. The free API tier may sleep and therefore does not satisfy an always-on experience.
- Docker-based Engineering Arena execution requires a Docker daemon and compatible host runtime. A standard hosted Python web service does not provide that capability automatically; sandbox execution must remain fail-closed until a dedicated isolated runner is deployed and verified.
- OAuth, AI provider and Razorpay features remain disabled until their provider credentials and callback URLs are configured.
- The hosted app is a personal OS deployment. Do not expose it publicly until the principal provisioning credential is stored securely and access is verified.
