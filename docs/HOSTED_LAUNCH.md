# Companion OS — Free Hosted Launch

This deployment path uses Cloudflare Pages for the React frontend, Render Free for the FastAPI backend, and Neon PostgreSQL for persistent relational data.

## Free-tier architecture and trade-offs

- **Cloudflare Pages:** hosts the static React/Vite frontend over HTTPS and can deploy from GitHub.
- **Render Free:** hosts the FastAPI API. Free web services spin down after inactivity and may take about a minute to wake. This is a development/pilot deployment, not an always-on production service.
- **Neon PostgreSQL:** supplies persistent PostgreSQL. Do not use Render's free PostgreSQL for durable data because its free database has a limited lifetime.
- **GitHub Actions:** runs repository checks. Cloudflare Pages and Render can deploy from the selected branch after their Git integrations are configured.

## 1. Connect Cloudflare Pages

1. In Cloudflare Dashboard, open **Workers & Pages → Create → Pages → Connect to Git**.
2. Select repository `DHRITII-AS11/companion-os`.
3. Select deployment branch `deploy/hosted-launcher-render` for the initial pilot. Do not select `main`.
4. Set the project root directory to `frontend`.
5. Set build command to `npm ci && npm run build` and output directory to `dist`.
6. Add build environment variable `VITE_API_BASE_URL` after the Render API URL exists (for example, `https://companion-os-api.onrender.com`).
7. Save and deploy. Record the exact `*.pages.dev` hostname Cloudflare assigns.

## 2. Create persistent PostgreSQL on Neon

1. Create a Neon project in the region closest to the Render Singapore service, if available.
2. Create/use a PostgreSQL database and copy its pooled or direct connection string with TLS enabled.
3. Use SQLAlchemy/psycopg format: `postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require`.
4. Keep this URL private. Add it only to the Render service environment as `DATABASE_URL`; never commit it or paste it into chat.

## 3. Create the Render backend from this Blueprint

1. In Render, create a **Blueprint** from this repository and select `deploy/hosted-launcher-render`.
2. Review the service before applying. The API is configured on the **Free** plan.
3. Supply `DATABASE_URL` and `CORS_ORIGINS` when prompted. Set `CORS_ORIGINS` to the exact Cloudflare Pages origin, e.g. `https://your-project.pages.dev` (no trailing slash).
4. Keep generated values for `API_TOKEN`, `PRINCIPAL_TOKEN_SECRET`, `OAUTH_STATE_SECRET` and `TOKEN_ENCRYPTION_KEY` private.
5. Wait for deployment and check `/health` and `/ready` on the Render service URL.

## 4. Connect frontend to API

1. In Cloudflare Pages → project → Settings → Environment variables, set `VITE_API_BASE_URL` to the exact Render API origin.
2. Trigger a new frontend deployment because Vite embeds this value at build time.
3. Confirm API CORS allows the exact `pages.dev` origin and Render trusted hosts includes the Render API hostname.

## 5. First-use validation

- Load the frontend and confirm API connectivity.
- Provision a principal using the master `API_TOKEN` once through the supported Settings flow; do not use the master token as a normal browser session token.
- Sign in, create a record, reload, and confirm it persists in Neon.
- Test sign-out and sign-in again.
- Install the HTTPS frontend as a Windows app using Chrome/Edge → menu → **Install page as app** (wording may vary).

## Continuous deployment

- Cloudflare Pages deploys the configured GitHub branch on accepted commits.
- Render Blueprint auto-deploys the API on commits to its connected branch.
- GitHub Actions remains the quality gate; keep changes in pull requests and deploy only from the reviewed deployment branch.
- PR #5 targets `integration/companion-os-predeploy`; this deployment branch remains separate until reviewed and merged by an authorized maintainer.

## Release and operational boundaries

- Free Render web services sleep when idle; first-request cold starts are expected. This does not provide an always-on experience.
- Render Free has ephemeral local storage. User uploads and project artifacts must use durable object storage (e.g. Cloudflare R2) before relying on them.
- The in-process scheduler is disabled because a sleeping free service cannot guarantee scheduled execution.
- Docker-based Engineering Arena execution needs a dedicated isolated runner; it is not provided by this Render Python service.
- OAuth, AI provider and payment integrations need real provider credentials and callback configuration.
- This is a pilot deployment. Complete security review, backup/restore testing, all six end-to-end acceptance journeys, and an appropriate always-on hosting plan before production use.
