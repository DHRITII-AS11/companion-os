# Companion OS — Hosted Pilot Deployment

This guide documents the verified frontend hosting path and the configuration still required to connect the application to its API. A page loading successfully proves only that the static frontend is reachable; it does **not** prove that authentication, persistence, or backend workflows are working.

## Current deployment facts

- **Frontend:** Cloudflare Worker Static Assets, Worker name `companion-os`.
- **Verified frontend URL:** https://companion-os.dhritii-designs.workers.dev/
- **Worker configuration:** `frontend/wrangler.jsonc`; static output is `frontend/dist`.
- **Backend blueprint:** `render.yaml` defines a Render web service named `companion-os-api`, with health check `/ready`. The expected hostname from its `TRUSTED_HOSTS` setting is `companion-os-api.onrender.com`; confirm the service actually exists and is healthy in Render before treating this as a live API URL.
- **Database:** Neon PostgreSQL is the intended durable database. A valid TLS-enabled `DATABASE_URL` must be configured in Render.

## 1. Cloudflare Workers frontend

The production Worker URL above has been opened successfully. Its repository configuration is:

- Root directory: `frontend`
- Install/build: `npm ci && npm run build`
- Deploy: `npx wrangler deploy`
- Wrangler config: `wrangler.jsonc`
- Assets directory: `./dist`

Do not configure this deployment as Cloudflare Pages; this repository uses Workers Static Assets.

## 2. Render API

The repository's `render.yaml` declares the API service. In the Render dashboard, verify that the service is deployed and that its latest deployment is healthy.

Required environment configuration:

- `DATABASE_URL`: Neon PostgreSQL connection string with TLS enabled.
- `CORS_ORIGINS`: exact origin `https://companion-os.dhritii-designs.workers.dev` (no trailing slash).
- `API_TOKEN`, `PRINCIPAL_TOKEN_SECRET`, `OAUTH_STATE_SECRET`, `TOKEN_ENCRYPTION_KEY`: keep generated secrets private; never commit or paste them into chat.
- `TRUSTED_HOSTS`: must include the actual Render API hostname.

The Render Blueprint's readiness route is `/ready`. Verify it in a browser after deployment. A successful response is required before connecting the frontend. Render Free services may sleep when idle and cold-start on the first request; this is a pilot limitation, not an always-on production configuration.

## 3. Connect the frontend to the API

The frontend reads `VITE_API_BASE_URL` at **build time**. It must be an absolute HTTPS API origin. Setting it after a build does not change the already-generated JavaScript bundle.

1. Confirm the actual Render API hostname and that `/ready` responds successfully over HTTPS.
2. In the Cloudflare Worker build settings, set `VITE_API_BASE_URL` to that exact API origin (for example, `https://companion-os-api.onrender.com` only if that is the live service hostname).
3. Set Render `CORS_ORIGINS` to exactly `https://companion-os.dhritii-designs.workers.dev`.
4. Confirm Render `TRUSTED_HOSTS` includes the API hostname.
5. Trigger a new Worker build/deployment so Vite embeds the API origin.
6. Open the app and verify API-backed requests in the browser. Test health, authentication, create/read persistence, and sign-out/sign-in; do not infer API health from the homepage loading.

If the production frontend reports `VITE_API_BASE_URL must be configured`, the Worker was built without the required variable or has not been rebuilt since it was set.

## 4. Authentication rollout status

The current `main` frontend and the Stage 2 identity branch are not interchangeable. The Stage 2 work adds Companion ID/password registration and login, trusted-device pairing, and Android recovery. It remains in review branches until automated checks and the physical-device/security acceptance gates are completed. Do not assume those screens or flows are present in the live deployment until the Stage 2 pull requests are merged and the frontend is redeployed.

Never use the Render master `API_TOKEN` as a user's daily login credential. Never ask a user to paste production secrets into chat.

## 5. Release acceptance checklist

- [ ] Render API service exists and `/ready` is healthy over HTTPS.
- [ ] Neon database is connected with TLS; migrations and backup/restore are verified.
- [ ] Worker build contains the correct `VITE_API_BASE_URL`.
- [ ] CORS allows the exact Worker origin; trusted hosts match the API hostname.
- [ ] Browser authentication works against the deployed API.
- [ ] Create, reload, and read-back prove persistent database storage.
- [ ] Sign-out and sign-in work.
- [ ] Stage 2 physical Android acceptance: install APK, pair via QR, verify hardware-backed key and strong-biometric signing, approve recovery, and test device revocation.
- [ ] Independent review of authentication and recovery security.
- [ ] All six end-to-end acceptance journeys pass before production claims or licensing.

## Operational boundaries

- Render Free services can sleep and have cold starts; this is not an always-on production service.
- Do not rely on local ephemeral disk for user uploads or project artifacts. Durable object storage is required.
- The in-process scheduler is disabled; scheduled work needs a reliable external scheduler/worker.
- Docker-based Engineering Arena execution requires a dedicated isolated runner.
- OAuth, AI provider, and payment integrations require real provider credentials and callback configuration.
- Keep the service classified as a hosted pilot until the release acceptance checklist is complete.
