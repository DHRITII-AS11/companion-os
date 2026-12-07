# Companion OS — Personal Growth Edition

Companion OS is a local-first personal operating environment for **Learn, Engineer, Practise, Build, Earn and Grow**. It combines learning, software-engineering practice, projects, creator workflows, a personal AI companion and evidence-based planning in one application.

The product scope is a personal growth OS, not a general-purpose multi-user SaaS or a real-time team collaboration service. The backend includes principal-aware authentication and ownership boundaries; those controls do not imply that every domain is a supported public multi-tenant product.

## Platform capabilities

- **Personal AI Kernel:** persistent conversations, explicit memory management, retrieval and optional model-assisted responses.
- **Academy:** learning paths, course/lesson repository, gated skill progression, source-grounded Knowledge Library, quizzes and project evidence.
- **Daily OS:** consent-controlled activity evidence, learner state, explainable recommendations, adaptive schedules and optional experimental assessment model.
- **Engineering:** DSA and industry tracks, C/Python/JavaScript/SQL practice, hidden-test assessment, interview mode, mentor and isolated sandbox workflows.
- **Build & Career:** Project Forge, missions, incident investigations, portfolio evidence and career gap analysis.
- **Creator Studio:** editable/revisioned drafts, review-first publishing and credential-gated GitHub, LinkedIn, YouTube and Instagram integrations.
- **Companion & Character Studio:** Three.js GLB viewer, procedural fallback avatar, character profiles, timelines, speech, rendering and export adapters.
- **Intelligence Hub:** context retrieval, knowledge graph, project/agent telemetry, adaptive plans, operational health and data export.
- **Business & Growth:** management ledger, invoice lifecycle, Razorpay payment/subscription workflows, usage quotas and consent-aware personal analytics.
- **Proactive & Security:** persistent in-app notifications, principal-scoped audit records, token revocation/rotation, rate limiting, liveness and readiness checks.

See `docs/PRODUCT_SPEC.md` for product intent and `docs/PLATFORM_COMPLETION_AUDIT.md` for the active pre-deployment completion gates.

## Stack

- Frontend: React, TypeScript, Vite, Three.js, Monaco Editor
- Backend: Python, FastAPI, SQLAlchemy, Pydantic
- Persistence: SQLite for local development; PostgreSQL for production
- API: REST under `/api/v1`
- Migrations: Alembic
- Baseline AI: deterministic local handlers; optional OpenAI-compatible model provider
- Isolated code execution: Docker-gated, with no host-execution fallback

## Local development

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements-lock.txt  # exact-version CI lock; use requirements.txt for a source-only install
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Set `VITE_API_BASE_URL` when the API is not available at `http://127.0.0.1:8000`. Do not put server credentials in Vite environment variables.

### Tests and builds

```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
```

```bash
cd frontend
npm ci
npm ci
npm run build
npm run test:e2e
```

The latest recorded successful CI run at commit `2933d16f321458fed09ca9d815f8a6efc8bce56c` reported 237 backend tests passed, 3 skipped, 3 live Docker sandbox checks passed (Python, C and JavaScript), 5 SQLite migration tests passed, PostgreSQL migration integration passed and the frontend production build passed. This is a repository verification checkpoint, not a claim that target-machine runtimes or external services have been tested.

## Authentication model

- Users create an account and sign in with an email address and password using `POST /api/v1/auth/register` and `POST /api/v1/auth/login`.
- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes; plaintext passwords are never persisted. Email addresses are normalized and unique.
- Successful registration/login returns a signed, expiring principal access token. The frontend stores that session token in this browser's local storage and sends it as `Authorization: Bearer <token>`.
- `PRINCIPAL_TOKEN_SECRET` signs user sessions and remains a required, strong backend secret. `API_TOKEN` remains server-side for operator recovery/legacy provisioning only; it is never entered in the user-facing authentication form.
- `POST /api/v1/auth/logout` revokes all issued tokens for the authenticated principal. Existing operator token rotation remains available for recovery.
- Email verification and self-service password-reset email delivery are not included until an email delivery provider is configured.

## Optional integrations and runtime dependencies

External capabilities are intentionally credential- and runtime-gated.

- **Docker:** Engineering Arena/Lab execution needs the supported Docker images. Missing Docker must fail closed; never enable a host-execution fallback.
- **AI provider:** set `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL` on the backend to enable model-assisted chat/tutoring/typed agent artifacts. Deterministic local behavior remains available without a provider.
- **OAuth:** GitHub, Google/YouTube, LinkedIn and Meta/Instagram require provider applications, HTTPS callback URLs, `OAUTH_STATE_SECRET` and a valid Fernet `TOKEN_ENCRYPTION_KEY`. The UI supports reconnect and local credential removal; remote grants must be revoked separately in provider account settings. Provider app review and scopes are external prerequisites.
- **Razorpay:** configure `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET`; test orders, subscriptions, refunds and webhook reconciliation in provider test mode before live use.
- **Character Studio:** Blender 4.x, FFmpeg, eSpeak NG/Piper and Montreal Forced Aligner are optional target-machine dependencies for the corresponding model, speech, render and forced-alignment workflows. The procedural avatar is a fallback; the Blender generator produces a starter asset, not a final bespoke character.
- **Local retrieval:** optional SentenceTransformer retrieval requires model weights already present on disk. The application does not download model weights automatically. Scanned-PDF OCR is available through the optional `requirements-knowledge.txt` adapter plus the Tesseract system binary; processing is bounded to six image pages per upload.
- **Technology intelligence:** uses a bounded allowlist of official RSS sources. It is not broad web research or an independent fact-checking service.

See `backend/.env.example`, `docs/OPERATOR_SETUP.md`, `docs/SANDBOX.md` and `docs/COMPANION_3D.md` for exact configuration.

## Production boundary

Production requires PostgreSQL with TLS, Alembic migrations at head, distinct strong secrets, HTTPS origins/hosts, secure proxy configuration, shared database-backed rate limiting, scheduler operation, encrypted off-host backups and tested restoration. Live provider verification, Docker/Blender/FFmpeg browser QA, monitoring/alerting and independent security/accessibility reviews remain environment-specific release gates.

- Notifications currently provide durable in-app delivery; email, SMS and push delivery are not claimed.
- The business ledger and invoice lifecycle are internal management tools, not statutory accounting, tax or invoicing certification.
- Open-response quiz feedback is advisory; it is not a validated semantic correctness judge.
- Daily OS assessment prediction is experimental and low-confidence, not certification or a high-impact decision system.
- Distributed durable workers, broad feed fact verification and real-time team collaboration are not claimed as complete. OCR is optional and must be enabled with its Python packages and Tesseract system binary.

## Documentation

- `docs/PRODUCT_SPEC.md` — product scope and six objectives
- `docs/WORKSTREAM4_COMPLETION.md` — Companion, Voice, 3D Avatar, Creator Studio and Career Intelligence implementation plus release acceptance boundaries
- `docs/WORKSTREAM5_COMPLETION.md` — Platform Integrations, Billing, Business Intelligence, Personal Analytics, Proactive Intelligence and Consent/Privacy/Data Rights
- `docs/WORKSTREAM6_COMPLETION.md` — Authentication, principal isolation, database migrations, API security, reliability, automated tests, Playwright browser acceptance and dependency/documentation boundaries
- `docs/TROUBLESHOOTING.md` — local setup, API/authentication errors, migrations, CORS, OAuth, Razorpay, sandbox, OCR, media runtimes and recovery
- `docs/PLATFORM_COMPLETION_AUDIT.md` — active product-completion workstreams and acceptance journeys
- `docs/ARCHITECTURE.md` — system architecture
- `docs/API.md` — API reference
- `docs/SECURITY.md` — security model and configuration
- `docs/PRODUCTION_OPERATIONS.md` — operations, backups and recovery
- `docs/DAILY_OS_DATA_LIFECYCLE.md` and `docs/DAILY_OS_ML.md` — learner-data and model boundaries
- `docs/PHASES_11_TO_14.md` — business, growth, proactive and security implementation
