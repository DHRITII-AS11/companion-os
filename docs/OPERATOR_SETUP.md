# Companion OS — Operator Setup and External Prerequisites

This document lists the runtime dependencies and credentials that are intentionally not bundled in the source archive. The application keeps a human-maintained range-based source manifest in `backend/requirements.txt`, an exact-version CI/development lock in `backend/requirements-lock.txt`, and optional feature dependencies in separate files.

## 1. Backend installation

```bash
cd backend
python -m venv .venv
# Activate the environment, then:
pip install -r requirements-lock.txt
# CI installs this exact lock; requirements-dev.txt is a range-based convenience manifest for source-only setups.
```

Optional feature groups:

```bash
pip install -r requirements-knowledge.txt
pip install -r requirements-neural-retrieval.txt
pip install -r requirements-character-studio.txt
```

- `requirements-knowledge.txt`: PDF/DOCX parsing and PDF test fixtures.
- `requirements-neural-retrieval.txt`: optional local SentenceTransformer embeddings for memory and Knowledge Library retrieval. Download the model separately and point `COMPANION_EMBEDDING_MODEL` to its local directory; the application does not download weights.
- `requirements-character-studio.txt`: optional Diffusers, local TTS and image/audio adapters. PyTorch hardware compatibility depends on the target machine.

## 2. Required security configuration

Copy `backend/.env.example` to `backend/.env` and set unique production secrets. At minimum:

- `ENVIRONMENT=production`
- `API_TOKEN`: high-entropy master provisioning/recovery secret, at least 32 characters
- `PRINCIPAL_TOKEN_SECRET`: a separate high-entropy signing secret, at least 32 characters; never reuse API_TOKEN
- `TOKEN_ENCRYPTION_KEY`: Fernet-compatible key generated for this deployment
- `OAUTH_STATE_SECRET`: high-entropy OAuth state-signing secret
- `DATABASE_URL`: PostgreSQL URL with TLS for production
- `CORS_ORIGINS`: exact frontend origin(s), not `*`
- `TRUSTED_HOSTS`: exact public API hostnames
- `MAX_REQUEST_BYTES`, `MAX_UPLOAD_BYTES`, `MAX_MEDIA_UPLOAD_BYTES`
- `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`

Do not commit `.env`, database files, uploaded media, OAuth tokens or model weights. Behind a reverse proxy, configure Uvicorn proxy headers with only the trusted proxy IP/CIDR.

## 3. Frontend installation

```bash
cd frontend
npm ci
npm run build
npm run dev
```

Set `VITE_API_BASE_URL` to the backend URL. Production builds require this variable to be an absolute HTTPS API origin; missing or non-HTTPS configuration fails visibly rather than falling back to localhost. The committed `package-lock.json` and exact versions in `package.json` are authoritative; use `npm ci` rather than floating dependency resolution. Run browser checks with `npm run test:e2e`. The application uses React, Vite, TypeScript, Three.js, Monaco Editor and Mermaid.

## 4. Docker code sandbox

Install Docker Engine/Desktop and verify that the backend process can access the Docker daemon. The execution service uses bounded containers with no network, read-only source mounts, resource/time limits and no host-execution fallback. Because the runner uses `--pull=never`, pre-pull these images on the Docker host before running challenges: `python:3.12-alpine`, `gcc:13-alpine` and `node:22-alpine`. Run the sandbox smoke tests before enabling public access.

## 5. Character Studio and companion media

- Install Blender 4.x and set `BLENDER_BIN` to the executable path.
- Install FFmpeg and ensure it is on `PATH`.
- For image generation, install the Character Studio extras and place compatible Diffusers model weights locally; set `COMPANION_DIFFUSERS_MODEL`.
- For neural TTS, install Piper and configure `COMPANION_PIPER_BIN` and `COMPANION_PIPER_MODEL`.
- For forced phoneme alignment, install Montreal Forced Aligner separately and configure `COMPANION_MFA_BIN`, `COMPANION_MFA_DICTIONARY` and `COMPANION_MFA_ACOUSTIC_MODEL`.
- If optional runtimes are absent, deterministic SVG, browser TTS or estimated timing fallbacks remain available where documented.

## 6. OAuth providers

Register each provider application and configure callback URLs exactly as below (adjust hostname/port to deployment):

- GitHub: `/api/v1/integrations/github/callback`
- Google: `/api/v1/integrations/google/callback`
- LinkedIn: `/api/v1/integrations/linkedin/callback`
- Meta: `/api/v1/integrations/meta/callback`

Set the matching client ID, client secret and redirect URI in `.env`. OAuth state is signed, one-time and expires after ten minutes. Access and refresh tokens are encrypted at rest.

Provider prerequisites:

- GitHub: repository content write permission for publishing project artifacts and the learning journey.
- Google: YouTube Data API enabled and `youtube.upload` scope approved. Creator Studio uploads MP4/MOV/WebM files up to 250 MB using resumable upload.
- LinkedIn: `w_member_social` permission and an app authorized for the target member. Text-only posts are supported.
- Meta: `instagram_basic`, `instagram_content_publish`, `pages_show_list` and `pages_read_engagement` permissions. The Facebook user must administer a Page linked to an Instagram professional account. Image posts require a public HTTPS image URL. Reels/video publishing is not included.

Set `LINKEDIN_API_VERSION` and `META_GRAPH_VERSION` to versions currently enabled for your provider applications. App review, permission approval, redirect URI validation and live publication tests are operator responsibilities.

## 7. Razorpay billing

Configure `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` and the public webhook URL `/api/v1/payments/razorpay/webhook`. Keep secrets server-side. Test order creation, payment signature verification, webhook replay handling, subscription lifecycle and refunds in Razorpay test mode before production.

## 8. Final smoke-test sequence

1. Run backend tests: `cd backend && PYTHONPATH=. python -m pytest -q`.
2. Run Python compilation: `python -m compileall -q backend/app`.
3. Install frontend dependencies and run `npm run build`.
4. Verify health/status, API token enforcement, CORS, trusted hosts and rate limits.
5. Run a Docker sandbox Python/C/JavaScript sample and confirm network isolation.
6. Open the Blender-generated GLB in the Three.js viewer and inspect skeleton, facial shape keys, animation clips and materials.
7. Verify local TTS, audio playback, viseme timing and forced alignment if enabled.
8. Connect each OAuth provider and test publication with private/unlisted or test content first.
9. Test Razorpay in test mode, including webhook signatures and duplicate events.
10. Review logs, backups, restore procedures, HTTPS, reverse-proxy configuration and a production security assessment.

## 9. Implemented boundaries

The source code includes local feature logic and adapters for the integrations listed above. External provider credentials, provider app review, target-machine Blender/Docker/FFmpeg execution, frontend package installation, production hosting and independent security review cannot be validated inside this development environment. Instagram image publishing requires a publicly hosted image URL; Instagram Reels/video and additional provider adapters remain future work. Scanned-PDF OCR is an optional adapter requiring `requirements-knowledge.txt` plus a Tesseract system binary; its target-machine quality still needs validation. Open-ended quiz scoring remains advisory keyword coverage, not validated semantic grading.


## Optional scanned-PDF OCR

Install the Python adapters:

```bash
pip install -r backend/requirements-knowledge.txt
```

Install the Tesseract OCR system binary and English language data using the target operating system's package manager. Confirm `tesseract --version` works in the same environment that runs FastAPI. If it is not on `PATH`, set `TESSERACT_CMD` to the absolute executable path. Set `TESSERACT_LANG` to an installed language code (default: `eng`).

OCR is attempted only for image-bearing PDF pages with little/no selectable text. Processing is limited to six image pages per upload, three seconds per page and three million rendered pixels per page. The document detail, search chunks and citations retain extraction provenance (`tesseract-ocr` or `mixed-pdf-ocr`). Missing Tesseract returns HTTP 503; page/pixel/time limits return explicit errors. OCR accuracy and language packs must be validated against representative target-machine scans before relying on extracted material.
