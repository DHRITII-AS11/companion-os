# Companion OS — Personal Growth Edition

A new local-first personal AI growth environment based on the recovered `PART1.rtf` requirements: Learn, Engineer, Practise, Build, Earn and Grow.

## Stack
- React + TypeScript + Vite + Three.js
- Python + FastAPI + SQLAlchemy
- SQLite by default; PostgreSQL via `postgresql+psycopg://` with the declared psycopg driver
- REST API under `/api/v1`
- Local deterministic content generation; no external AI key required for baseline workflows

## Start
Backend:
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Production only: run migrations before starting the app
# alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
Frontend, in another terminal:
```bash
cd frontend
npm install
npm run dev
```
API docs: http://127.0.0.1:8000/docs

Tests:
```bash
cd backend
pytest -q
```

First run creates `backend/companion_os.db` and seeds courses, challenges, balanced daily feed, integration metadata and a Personal Engineering HQ workspace.

## Optional integrations and runtime requirements

- Engineering Lab Python execution requires Docker and a pre-pulled runtime image: `docker pull python:3.12-alpine`. The API refuses to execute code on the host if Docker is missing. See `docs/SANDBOX.md`.
- GitHub OAuth and learning-journey publishing require a GitHub OAuth App plus `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI`, `GITHUB_SUCCESS_URL`, `OAUTH_STATE_SECRET` and a generated Fernet `TOKEN_ENCRYPTION_KEY`.
- Razorpay one-time INR orders, merchant-plan subscriptions, explicit-confirmation cancellation/refunds and signed webhook reconciliation require `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET`. Configure subscription plans in the merchant dashboard.
- Daily technology intelligence reads allowlisted GitHub, Python, Mozilla, Microsoft, Docker, NVIDIA and Google developer RSS feeds. It is not broad web research or a fact-checking engine.
- The Blender character generator is in `assets/blender/create_companion.py`; run it with Blender 4.x to create the rigged `.blend` and `.glb`. The script is syntax-checked; scene generation and visual QA must be performed on the target machine.
- Model-assisted kernel chat, Academy tutoring and typed agent artifacts are available through an optional OpenAI-compatible provider; no provider key is bundled. Social publishing is implemented for LinkedIn text, YouTube video and Instagram image posts, subject to provider credentials and app permissions. Phoneme-aligned imported-audio processing uses the optional Montreal Forced Aligner; generated speech viseme timing remains estimated unless the configured alignment workflow is used.
- The local-first release is single-user. Production-grade multi-tenant identity, distributed workers/rate limiting and independently audited code isolation are not claimed.

See `docs/IMPLEMENTATION.md`, `docs/SECURITY.md`, `docs/COMPANION_3D.md` and `docs/SANDBOX.md` for precise implementation boundaries.

This is a clean new implementation, not a byte-for-byte recovery of unavailable previous source code.


## Optional AI and billing integrations

- Model-assisted chat, Academy tutoring and typed agent artifacts: configure `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL` in `backend/.env`. Deterministic local handlers remain available without these credentials.
- Razorpay one-time payments, subscriptions, cancellations and refunds: configure `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` and `RAZORPAY_WEBHOOK_SECRET`. Subscription creation also requires a plan created in the Razorpay merchant dashboard. Configure the signed webhook endpoint in that dashboard.
- The Billing section exposes local subscription and payment records, cycle-end cancellation and explicit-confirmation refunds. Never expose provider secrets in frontend environment variables.

## Character Studio (CR-26)

Character Studio is available from the navigation. It supports persistent character profiles, reference uploads, optional local Diffusers image generation, eSpeak/Piper speech, speaker-aware script parsing, editable/versioned timelines, MP4/SRT/WAV export and Blender GLB export. The deterministic SVG character path works without model weights.

Install optional Python packages when using the corresponding media features:

```bash
pip install -r backend/requirements-character-studio.txt
```

Install FFmpeg, eSpeak NG or Piper, and Blender 4.x separately. Set `COMPANION_DIFFUSION_MODEL`, `COMPANION_PIPER_MODEL` and `BLENDER_BIN` in `backend/.env` where applicable. For transcript-aligned imported audio, install Montreal Forced Aligner and configure `COMPANION_MFA_BIN`, `COMPANION_MFA_DICTIONARY` and `COMPANION_MFA_ACOUSTIC_MODEL`. See `docs/COMPANION_3D.md` and `docs/API.md` for configuration and boundaries.

## Engineering Arena and delivery workflows

Engineering Arena adds DSA (C/Python), JavaScript/Python engineering challenges, SQL practice, hidden-test scoring, progressive hints, code review/interview modes, pattern discovery, achievements and specialized track workspaces. Pull the isolated execution images when Docker is available:

```bash
docker pull python:3.12-alpine
docker pull gcc:13-alpine
docker pull node:22-alpine
```

Mission Control, Project Forge, Proof of Skill and Career Intelligence are available under **Academy Workflows**. Local team-role simulation is provided; real multi-user collaboration requires a separate identity and synchronization service. See `docs/ENGINEERING_ARENA.md` and `docs/API.md`.

Academy capabilities that have a linked Engineering Arena challenge enforce an assessment gate: the accepted hidden-test attempt must be verified before the Practice stage and project submission can proceed. The Academy also includes a structured course/lesson repository, reflection-based progress, a source-grounded Knowledge Library, evidence-weighted skill intelligence and non-punitive retention refreshers. The selected Academy skill is preserved while navigating to the challenge and back.

Specialist agents support approval-first tool plans. Plans are role-scoped, sequential, checkpointed and audited; failed steps can be corrected and retried without replaying completed steps. No arbitrary shell or unapproved external side effects are exposed.


Optional learned memory retrieval can be enabled with `pip install -r backend/requirements-neural-retrieval.txt` and `COMPANION_EMBEDDING_MODEL` pointing to a model directory already present on disk. Without a local model, memory search uses BM25-style lexical ranking. The application does not download model weights automatically.


Optional social integrations: configure `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`, `LINKEDIN_REDIRECT_URI`, `LINKEDIN_API_VERSION`, `OAUTH_STATE_SECRET` and `TOKEN_ENCRYPTION_KEY`. LinkedIn text publishing and YouTube resumable video upload are implemented for reviewed Ready drafts. Meta/Instagram image publishing uses a public HTTPS image URL and a linked professional account. Provider app approval and scopes are external prerequisites; Instagram Reels/video publishing is not included.

Meta/Instagram environment variables: `META_CLIENT_ID`, `META_CLIENT_SECRET`, `META_REDIRECT_URI`, `META_GRAPH_VERSION`. The connected Facebook account must have a professional Instagram account linked to a Page and the requested content-publishing scopes approved.


## Creator platform connections

Optional Google/YouTube, LinkedIn and Meta/Instagram OAuth settings are in `backend/.env.example`. Configure the provider client ID/secret, callback URL, `OAUTH_STATE_SECRET`, `TOKEN_ENCRYPTION_KEY` and HTTPS `SOCIAL_SUCCESS_URL`. Creator publishing is review-first: a draft must be Ready and each external upload requires explicit confirmation. YouTube accepts bounded MP4/MOV/WebM uploads through resumable transfer; Instagram image publishing requires a linked professional account and a public HTTPS image URL; LinkedIn supports text posts. Provider app review, account permissions and live publishing must be verified with your own accounts.


## Current verification boundary

- Backend automated suite: 129 tests pass from a clean test database.
- Python application and Blender generator scripts compile.
- Frontend TypeScript checks pass using temporary declarations for unavailable third-party package types; the full Vite build still requires `npm install` on the target machine.
- Live Blender, Docker, FFmpeg, local TTS, model weights and provider OAuth/payment flows require the corresponding target-machine runtime or user credentials.

## Sakura Glass Academy

The Academy now opens in the **Sakura Glass** environment: a Japanese-inspired, professional technical learning workspace with Sakura Night/Day themes, adjustable accent and glass opacity, Learning Universe, Study Studio, Visual Lab, Practice Hub, Revision Center, Project Forge and Proof of Skill. It reuses the existing persisted Academy, Engineering Arena, Academy Intelligence and project/evidence engines. See `docs/SAKURA_GLASS_ACADEMY.md` for the design system, feature map and verification boundaries.

## Intelligence Hub update

The updated build adds a cross-module Intelligence Hub for context retrieval, memory provenance, knowledge graph records, adaptive learning evidence, project artifact linking, agent telemetry, explainable recommendations, operations health, and logical data export. See [`docs/INTELLIGENCE_HUB.md`](docs/INTELLIGENCE_HUB.md) for routes, data boundaries, verification results, and remaining production work.
