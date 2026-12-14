<!-- Companion OS · repository landing page -->
<div align="center">

# ✨ Companion OS

### Your personal operating environment to learn, engineer, create, earn & grow.

<a href="https://companion-os.dhritii-designs.workers.dev/"><strong>🚀 OPEN LIVE PLATFORM</strong></a>
&nbsp; · &nbsp;
<a href="https://github.com/DHRITII-AS11/companion-os/issues">Report an issue</a>
&nbsp; · &nbsp;
<a href="docs/PRODUCT_SPEC.md">Product vision</a>

<img src="https://readme-typing-svg.demolab.com?font=Space+Grotesk&weight=600&size=20&pause=1100&color=7C6CFF&center=true&vCenter=true&width=720&lines=Learn+with+structure.;Build+with+engineering+discipline.;Turn+skills+into+proof+of+work.;Make+progress+visible." alt="Companion OS animated tagline" />

<br/>

[![CI](https://github.com/DHRITII-AS11/companion-os/actions/workflows/daily-os-ci.yml/badge.svg?branch=main)](https://github.com/DHRITII-AS11/companion-os/actions/workflows/daily-os-ci.yml)
[![Issues](https://img.shields.io/github/issues/DHRITII-AS11/companion-os?label=issues)](https://github.com/DHRITII-AS11/companion-os/issues)
[![Pull requests](https://img.shields.io/github/issues-pr/DHRITII-AS11/companion-os?label=pull%20requests)](https://github.com/DHRITII-AS11/companion-os/pulls)
[![Last commit](https://img.shields.io/github/last-commit/DHRITII-AS11/companion-os)](https://github.com/DHRITII-AS11/companion-os/commits/main)

</div>

---

> **One workspace. Six connected outcomes.**  
> Companion OS is a local-first, AI-assisted personal growth environment that connects learning, deliberate practice, engineering delivery, creative production, career development and personal operations.

## 🌐 Live platform

<div align="center">

### [companion-os.dhritii-designs.workers.dev →](https://companion-os.dhritii-designs.workers.dev/)

**Deployment:** Cloudflare Workers · **Worker:** `companion-os` · **Status:** Production deployment succeeded

</div>

The web frontend is deployed and reachable at the link above. Backend-dependent workflows still require the configured API service, database, and any relevant provider credentials/runtimes. A successful frontend deployment does not by itself certify every end-to-end feature or production integration.

## 🧭 Explore the platform

| Workspace | What it is designed to do |
|---|---|
| 🧠 **Personal AI Kernel** | Persistent companion conversations, local memory records, context retrieval and structured responses. Optional model-assisted behavior is configuration-dependent; deterministic fallbacks are identified as such. |
| 🎓 **Academy & Knowledge Library** | Structured capability paths, gated learning stages, courses and lessons, document ingestion, retrieval-assisted tutoring, quizzes, reflections, project submissions and evidence review. |
| 📅 **Daily OS & Growth** | Goals, daily planning, activity evidence, reminders, personal analytics, progress signals and next-action suggestions. Predictive claims remain bounded where longitudinal validation is unavailable. |
| 💻 **Engineering Arena & Lab** | DSA and engineering tracks, coding challenges, hidden-test assessment, hints, interview practice, specialist workspaces and Docker-gated code execution. |
| 🏗️ **Project Forge & Mission Control** | Project plans, tasks, files, execution evidence, incident investigations, delivery workflows, portfolio proof and optional GitHub publishing. |
| ✍️ **Creator Studio** | Drafting, editing, revision history and review-first publishing workflows for supported content channels. External publishing requires configured provider access and explicit confirmation. |
| 🎭 **Character Studio & Companion** | Character profiles, reference assets, 3D/GLB viewing, dialogue timelines, voice adapters, expressions, gestures and media workflows. Blender/FFmpeg/MFA capabilities depend on local runtimes and assets. |
| 🤖 **Agent Runtime & Intelligence Hub** | Specialist registry, sequential missions, scoped tools, checkpoints, structured artifacts, context and operational insights. This is not represented as unrestricted autonomous execution. |
| 📈 **Business & Earning** | Business records, billing and subscription workflows, payment-provider adapters, career pathways and opportunity-oriented planning. Live transactions require provider credentials and test-mode verification. |
| 🔐 **Settings & Security Operations** | Principal/session controls, integrations, consent and privacy controls, audit-oriented operations, readiness and system configuration. |

### 🔁 The connected growth loop

```mermaid
flowchart LR
    A["🎯 Set a goal"] --> B["🎓 Learn in Academy"]
    B --> C["🧩 Practise in Engineering"]
    C --> D["🛠️ Build a real project"]
    D --> E["📂 Capture evidence"]
    E --> F["📊 Review capability & progress"]
    F --> G["🚀 Choose the next action"]
    G --> B
    D --> H["✍️ Create & publish"]
    H --> I["💼 Portfolio / Career / Earning"]
```

The intention is to connect **learning → practice → delivery → evidence → reflection → next action**, rather than treating each module as an isolated dashboard.

## ⚡ What makes the system different

- **Evidence-linked progression:** learning stages, assessments and project reviews are designed to connect demonstrated work with capability signals.
- **Structured practice:** engineering exercises use defined challenges and hidden tests; code execution is Docker-gated and must not fall back to host execution.
- **Persistent workflows:** courses, lessons, goals, workspaces, drafts, missions and domain records are backed by application APIs and persistence.
- **Review-first external actions:** publishing and payment actions require configured providers and explicit controls.
- **Local-first foundations:** SQLite supports local development; PostgreSQL is the production persistence target.
- **Honest capability boundaries:** optional models, credentials, external runtimes and hardware-dependent features are identified rather than silently presented as universally available.

## 🧱 Architecture at a glance

```mermaid
flowchart TB
    U["🧑‍💻 Browser / React + TypeScript + Vite"]
    U --> UI["Product workspaces"]
    UI --> API["🔒 FastAPI · REST /api/v1"]
    API --> S["Domain services · validation · permissions"]
    S --> DB["🗄️ SQLAlchemy + Alembic"]
    DB --> SQL["SQLite · local"]
    DB --> PG["PostgreSQL · hosted"]
    S --> EXT["Optional adapters"]
    EXT --> O["OAuth · publishing · payments · AI"]
    EXT --> RT["Docker · Blender · FFmpeg · speech tools"]
    CF["☁️ Cloudflare Workers · static frontend"] --> U
```

| Layer | Stack |
|---|---|
| Frontend | React, TypeScript, Vite, Three.js, Monaco Editor, Mermaid |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic |
| Data & migrations | SQLite for local development, PostgreSQL for hosted deployments, Alembic |
| API | REST endpoints under `/api/v1` |
| Quality | pytest, Playwright, GitHub Actions |
| Deployment | Cloudflare Workers for frontend; backend and database configured separately |

## 🚀 Run locally

For complete environment setup, see **[Operator Setup](docs/OPERATOR_SETUP.md)**.

### Prerequisites

- Python 3.11 (same major/minor used by CI)
- Node.js 22 and npm
- Git
- Docker for isolated Engineering execution
- Optional runtimes (Blender, FFmpeg, Tesseract, speech/alignment tools) only for the features that use them

### 1 · Clone the repository

```bash
git clone https://github.com/DHRITII-AS11/companion-os.git
cd companion-os
```

### 2 · Start the backend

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

Install dependencies, configure local environment and start the API:

```bash
python -m pip install --upgrade pip
pip install -r requirements-lock.txt
pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env`, review local values, then:

```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Never commit `.env` or expose server-side credentials in frontend variables.

### 3 · Start the frontend

Open a second terminal at the repository root:

```bash
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite (normally **http://localhost:5173**). The local frontend expects the API at **http://127.0.0.1:8000** unless `VITE_API_BASE_URL` is configured.

### 4 · Run checks

```bash
# Backend
cd backend
PYTHONPATH=. python -m pytest -q
python -m compileall -q app

# Frontend (from frontend/)
npm run build
npm run test:e2e
```

Some checks require Docker, PostgreSQL, Tesseract or optional feature dependencies. A skipped environment-dependent test is not proof that its external integration works.

## 🗂️ Repository map

```text
.
├── .github/              # CI workflows, issue forms and PR guidance
├── .devcontainer/        # Development-container configuration
├── backend/              # FastAPI domains, services, migrations and tests
├── frontend/             # React application, UI components and browser tests
├── android/               # Trusted-device Android client
├── docs/                  # Product, architecture, setup, API and audit docs
├── assets/                # Application and Blender source assets
├── data/                  # Non-secret fixtures and schemas
├── scripts/               # Operational and database scripts
└── render.yaml            # Backend deployment blueprint
```

## 📚 Documentation map

| Read this | When you need to… |
|---|---|
| [Product Specification](docs/PRODUCT_SPEC.md) | Understand the product vision, objectives and specialist domains |
| [Architecture](docs/ARCHITECTURE.md) | Understand frontend, backend, persistence and trust boundaries |
| [API Reference](docs/API.md) | Work with REST endpoints |
| [Operator Setup](docs/OPERATOR_SETUP.md) | Install, configure and run the platform |
| [Hosted Launch](docs/HOSTED_LAUNCH.md) | Configure hosted frontend/backend/database services |
| [Platform Completion Audit](docs/PLATFORM_COMPLETION_AUDIT.md) | See active acceptance gates and what still needs verification |
| [Implementation Tracker](docs/IMPLEMENTATION.md) | Review implementation history and capability boundaries |
| [Security](docs/SECURITY.md) | Review authentication, secrets and security safeguards |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Diagnose common setup/runtime failures |
| [Contributing](CONTRIBUTING.md) | Follow the contribution workflow |

## 🛡️ Security & product boundaries

Companion OS is currently a **personal, local-first operating environment**, not a general-purpose multi-user SaaS or real-time team collaboration platform.

- Keep secrets on the backend. Never commit API keys, OAuth tokens, database URLs, signing keys or `.env` files.
- Docker-based code execution must fail closed if the isolated runtime is unavailable. Host execution is not an acceptable fallback.
- OAuth, publishing, payment, AI-provider and media-generation paths need their real credentials, provider approvals and live verification.
- In-app notification records do not imply external email, SMS or push delivery.
- Predictive learning/growth signals are bounded by available evidence and must not be treated as certification or professional advice.
- A passing CI run or successful frontend deployment does not establish full production readiness.

Read [Security](docs/SECURITY.md) and the [Platform Completion Audit](docs/PLATFORM_COMPLETION_AUDIT.md) before production use.

## 🤝 Contributing

Contributions are welcome when scoped, tested and documented.

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Check open [issues](https://github.com/DHRITII-AS11/companion-os/issues) and [pull requests](https://github.com/DHRITII-AS11/companion-os/pulls).
3. Create a focused branch; avoid direct changes to `main`.
4. Add/update tests and documentation for behavior changes.
5. Run relevant backend tests, frontend build and browser tests.
6. Never commit credentials, private user data, local databases or generated secrets.

For security vulnerabilities, follow [SECURITY.md](docs/SECURITY.md) and report privately.

## 🗺️ Project status

| Area | Current statement |
|---|---|
| Public frontend | ✅ Cloudflare Workers production deployment succeeded |
| Repository CI | 🔎 Check the live [GitHub Actions](https://github.com/DHRITII-AS11/companion-os/actions) status |
| Backend/API | ⚙️ Requires independent live health, database and CORS verification |
| External providers | 🔑 Credential- and provider-approval-dependent |
| Hardware/media workflows | 🧪 Require target-device/runtime testing |
| Stable release | 🚧 No platform-wide stable release published |

The active acceptance criteria live in [Platform Completion Audit](docs/PLATFORM_COMPLETION_AUDIT.md). Please use that document and current CI results—not an old implementation log—as the release source of truth.

## 📄 License

No license has been selected yet. Until a license is published by the project owner, no permission to copy, modify, redistribute or use this code is granted by this repository.

---

<div align="center">

**Built to turn intention into capability — and capability into proof.** ✨

[🌐 Open Companion OS](https://companion-os.dhritii-designs.workers.dev/) · [⭐ Star the repository](https://github.com/DHRITII-AS11/companion-os) · [🐛 Report a bug](https://github.com/DHRITII-AS11/companion-os/issues/new)

</div>
