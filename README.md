# Companion OS

**A personal operating environment for learning, engineering, building, creating and growing.**

Companion OS brings a personal AI companion, structured learning, software-engineering practice, project workflows and personal-growth tools into one workspace.

> **Project status:** Active development. This repository contains implemented application code, but not every feature or external integration is production-ready. Check the capability boundaries and release gates below before relying on a feature.

## Open the web application

**Hosted web app: Not yet publicly available.** The current Cloudflare deployment has not completed successfully, and no verified public frontend URL is recorded in this repository. Do not use the backend API URL as the website address.

- **Deployment and launch instructions:** [Hosted Launch](docs/HOSTED_LAUNCH.md)
- **Local browser access:** follow [Quick start](#quick-start); after running `npm run dev` in `frontend/`, open the local URL printed by Vite (normally `http://localhost:5173`).

Once the Cloudflare Pages deployment is successful, replace this status with the verified public application URL.


[![CI](https://github.com/DHRITII-AS11/companion-os/actions/workflows/daily-os-ci.yml/badge.svg?branch=main)](https://github.com/DHRITII-AS11/companion-os/actions/workflows/daily-os-ci.yml)
[![Issues](https://img.shields.io/github/issues/DHRITII-AS11/companion-os)](https://github.com/DHRITII-AS11/companion-os/issues)
[![Pull requests](https://img.shields.io/github/issues-pr/DHRITII-AS11/companion-os)](https://github.com/DHRITII-AS11/companion-os/pulls)

## What Companion OS includes

| Area | Purpose |
| --- | --- |
| Personal AI Kernel | Conversations, memory and context retrieval |
| Academy | Learning paths, lessons, quizzes and knowledge resources |
| Daily OS | Personal planning, activity evidence and recommendations |
| Engineering | Programming practice, assessments and isolated code execution |
| Build & Career | Project workflows, missions and portfolio evidence |
| Creator Studio | Drafting, revisions and review-first publishing workflows |
| Companion Studio | Character profiles, 3D viewing and speech/media adapters |
| Intelligence Hub | Context, project telemetry and personal insights |
| Business & Growth | Internal business records, billing adapters and analytics |
| Security & Operations | Authentication, audit metadata and operational health |

The [platform completion audit](docs/PLATFORM_COMPLETION_AUDIT.md) is the source of truth for incomplete workflows and release gates. Feature presence in the UI or source code is not, by itself, proof of end-to-end completion.

## Product boundaries

- Companion OS is currently scoped as a **local-first personal operating environment**, not a general-purpose multi-user SaaS or real-time team collaboration product.
- Deterministic local behavior is available for core flows. Model-assisted capabilities and provider integrations may require optional dependencies, local model assets or external credentials.
- Docker-based code execution must fail closed when its isolated runtime is unavailable; host execution is not an acceptable fallback.
- In-app notifications are implemented; external email, SMS and push delivery are not claimed as complete.
- Learning feedback, predictive assessments and generated recommendations have documented confidence and validation limits. They must not be treated as certification or professional advice.
- OAuth, payments, publishing, media generation and production infrastructure require provider-specific configuration and live verification.
- Production readiness is not implied by a passing repository CI run. See [Security](docs/SECURITY.md) and [Operator Setup](docs/OPERATOR_SETUP.md).

## Technology

- **Frontend:** React, TypeScript, Vite, Three.js, Monaco Editor and Mermaid
- **Backend:** Python, FastAPI, SQLAlchemy and Pydantic
- **Persistence:** SQLite for local development; PostgreSQL for production
- **API:** REST under `/api/v1`
- **Migrations:** Alembic
- **Testing:** pytest, Playwright and GitHub Actions

## Quick start

The detailed, maintained instructions are in [Operator Setup](docs/OPERATOR_SETUP.md). The commands below show the basic local-development flow.

### Prerequisites

- Python version supported by the backend lock file and CI configuration
- Node.js 22 and npm
- Git
- Docker only if you intend to use Engineering code-execution workflows

### Backend

From the repository root:

```bash
cd backend
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source .venv/bin/activate
```

Install dependencies and configure the local environment:

```bash
python -m pip install --upgrade pip
pip install -r requirements-lock.txt
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; Linux/macOS: `cp .env.example .env`). Review the values for local development. Never commit the resulting `.env` file.

Run migrations and start the API:

```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### Frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Vite prints the local frontend address. The default API is `http://127.0.0.1:8000`. If your API runs elsewhere, set `VITE_API_BASE_URL` in the frontend environment. Never put server-side credentials in `VITE_*` variables; frontend variables are exposed to the browser.

### Verify your setup

Backend:

```bash
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app
```

Frontend:

```bash
cd frontend
npm run build
npm run test:e2e
```

Some tests require Docker, PostgreSQL, Tesseract or optional feature dependencies. Consult the test output and [Operator Setup](docs/OPERATOR_SETUP.md); a skipped environment-dependent test is not evidence that the external integration works.

## Repository map

```text
.
├── .github/              # CI, issue forms and pull-request guidance
├── .devcontainer/        # Development-container configuration
├── backend/              # FastAPI application, migrations and tests
├── frontend/             # React application and browser tests
├── docs/                 # Architecture, setup, API and product documentation
├── assets/               # Application assets
├── data/                 # Non-secret application data and fixtures
├── scripts/              # Operational scripts
└── render.yaml           # Render deployment blueprint
```

## Documentation

| Document | Description |
| --- | --- |
| [Operator Setup](docs/OPERATOR_SETUP.md) | Dependencies, environment variables and optional integrations |
| [Architecture](docs/ARCHITECTURE.md) | System architecture and component boundaries |
| [API Reference](docs/API.md) | REST API reference |
| [Security](docs/SECURITY.md) | Authentication, secrets and production safeguards |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Common setup and runtime problems |
| [Platform Completion Audit](docs/PLATFORM_COMPLETION_AUDIT.md) | Active implementation gaps and acceptance criteria |
| [Product Specification](docs/PRODUCT_SPEC.md) | Product scope and objectives |
| [Hosted Launch](docs/HOSTED_LAUNCH.md) | Hosting and deployment notes |

## Contributing

Contributions are welcome when they are scoped, tested and documented. Before opening a pull request:

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Check existing issues and pull requests to avoid duplicate work.
3. Keep changes focused and preserve established product/security boundaries.
4. Add or update tests and documentation for behavior changes.
5. Run the relevant backend tests, frontend build and browser tests.
6. Never include credentials, private user data, generated media or local database files.

Use the repository's issue forms for bug reports and feature proposals. Security vulnerabilities must be reported privately; see [SECURITY.md](SECURITY.md).

## Project status and releases

This project is under active development. The default branch is the integration baseline; work should be proposed through focused branches and reviewed pull requests. Check [GitHub Actions](https://github.com/DHRITII-AS11/companion-os/actions) for the latest automated verification and the completion audit for deployment-specific work that CI cannot prove.

There is no published stable release at this time. Version labels in individual packages do not imply a platform-wide stable release.

## License

A license has intentionally **not** been selected yet. Until the project owner publishes one, no permission to copy, modify, redistribute or use this code is granted by this repository. License selection will be handled after the planned repository and product-readiness stages.
