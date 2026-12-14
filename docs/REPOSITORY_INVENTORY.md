# Repository Inventory — Companion OS

**Inventory ref:** `feature/companion-os-modular-platform`  
**Baseline commit:** `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Inventory status:** source-level inventory of the principal application surfaces. Runtime and deployment acceptance remain separate gates.

## 1. Repository structure and execution owners

| Area | Primary owner | Responsibility |
|---|---|---|
| API composition | `backend/app/main.py` | FastAPI lifecycle, middleware, root API routes, startup migrations/seeding, scheduler |
| Persistence | `backend/app/models.py`, `backend/app/db.py` | SQLAlchemy schema, request sessions, principal-aware ORM filtering, ownership assignment |
| Configuration | `backend/app/config.py` | Environment-backed settings and derived CORS/host allowlists |
| Authentication/security | `backend/app/security.py`, `backend/app/auth_routes.py`, `backend/app/security_ops.py` | Principal token issuance/verification, auth dependency, production configuration checks, rate limiting and security audit API |
| API contracts | `backend/app/schemas.py` | Pydantic request/response validation |
| Catalogue | `backend/app/catalog.py` | Resource type registry, starter courses/challenges, agent definitions |
| AI and retrieval | `backend/app/services.py`, `backend/app/intelligence.py`, `backend/app/companion_intelligence.py`, `backend/app/academy_intelligence.py`, `backend/app/intelligence_hub.py` | Chat/model integration, memory retrieval, domain intelligence and tutor functions |
| Academy | `backend/app/academy*.py`, `backend/app/academy_*.py` | Curriculum, workflows, content, evidence, performance, generation and intelligence |
| Engineering | `backend/app/engineering_routes.py`, `backend/app/incident_lab.py`, `backend/app/sandbox.py`, `backend/app/challenges.py` | Arena routes, incident exercises, challenge assessment and isolated execution |
| Character/media | `backend/app/character_studio/` | Character assets, render jobs, timeline and media workflows |
| Productivity/creator | `backend/app/productivity.py`, `backend/app/proactive.py` | Workspaces, creator drafts/publishing, reminders and notification processing |
| Knowledge | `backend/app/knowledge_library.py` | Knowledge document ingestion and retrieval |
| Analytics/evidence | `backend/app/daily_os_intelligence.py`, `backend/app/daily_os_ml.py`, `backend/app/personal_analytics.py`, `backend/app/business_intelligence.py` | Activity evidence, consent/retention, derived insights and business reporting |
| Agent execution | `backend/app/agent_runtime.py` | Approval-aware agent runtime and tool execution |
| Provider integrations | `backend/app/integrations.py` | GitHub/social OAuth, encrypted provider credentials and Razorpay operations |
| Frontend | `frontend/` | React + TypeScript + Vite client; Three.js character/3D foundation; Playwright browser tests |
| Database evolution | `backend/migrations/versions/` | Alembic migration chain; startup upgrades to head |
| CI and operations | `.github/workflows/`, `scripts/` | Backend/frontend CI, Postgres migration integration, sandbox/OCR live checks, backup/restore scripts |

## 2. API router registration inventory

The FastAPI composition root imports and registers these modular routers. Prefixes below are source-declared router prefixes where directly verified; some routers are mounted without an additional prefix.

| Module | Declared prefix / surface |
|---|---|
| `auth_routes.py` | `/api/v1/auth` |
| `security_ops.py` | `/api/v1/security` |
| `personal_analytics.py` | `/api/v1/analytics` |
| `proactive.py` | `/api/v1/proactive` |
| `daily_os_ml.py` | `/api/v1/daily-os/model` |
| `productivity.py` | `/api/v1/productivity` |
| `incident_lab.py` | `/api/v1/engineering-arena/incidents` |
| `academy_generation.py` | `/api/v1/academy/generation` |
| `engineering_routes.py` | Arena router mounted by `main.py`; inspect module for its exact prefix |
| `academy_workflows.py` | Academy workflow router mounted by `main.py`; inspect module for its exact prefix |
| `agent_runtime.py` | Agent runtime router mounted by `main.py`; inspect module for its exact prefix |
| `knowledge_library.py` | Knowledge Library router mounted by `main.py`; inspect module for its exact prefix |
| `academy_intelligence.py` | Academy intelligence router mounted by `main.py`; inspect module for its exact prefix |
| `academy_content.py` | Academy content router mounted by `main.py`; inspect module for its exact prefix |
| `academy_evidence.py` | Academy evidence router mounted by `main.py`; inspect module for its exact prefix |
| `academy_performance.py` | Academy performance router mounted by `main.py`; inspect module for its exact prefix |
| `character_studio/routes.py` | Character Studio router mounted by `main.py`; inspect module for its exact prefix |
| `intelligence_hub.py` | Intelligence Hub router mounted by `main.py`; inspect module for its exact prefix |
| `daily_os_intelligence.py` | Daily OS intelligence router mounted by `main.py`; inspect module for its exact prefix |
| `business_intelligence.py` | Business intelligence router mounted by `main.py`; inspect module for its exact prefix |

The composition root also declares legacy/core endpoints directly in `main.py`, including resource CRUD, chat, memory, missions, Academy, engineering challenge assessment, provider integration, and the implementation/capability endpoint. The exact route list is discoverable from FastAPI's generated OpenAPI document at runtime; this inventory does not substitute an unexecuted static route count for that runtime evidence.

## 3. Persistence inventory

The model declarations inspected in `backend/app/models.py` include:

- Principal/core: `UserIdentity`, `Resource`, `Conversation`, `Message`, `Memory`, `Workflow`, `WorkflowStep`.
- Activity/privacy: `ActivityEvent`, `ActivityConsent`, `ActivityConsentHistory`.
- Business/operations: `BusinessLedgerEntry`, `Notification`, `PaymentWebhookEvent`, `RateLimitBucket`.
- Security: `SecurityAuditEvent`.

Ownership policy in `backend/app/db.py`:
- Principal ORM criteria cover Resource, Conversation, Memory, Workflow, Message, WorkflowStep, ActivityEvent, ActivityConsent, ActivityConsentHistory, BusinessLedgerEntry, Notification and SecurityAuditEvent.
- Ownerless shared Resource reads are explicitly limited to the catalogue/feed allowlist: course, lesson, feed_item, challenge, intel_item, integration and knowledge_document.
- New private parent records receive the active principal on flush; Message and WorkflowStep creation requires a parent belonging to that principal.
- Shared catalogue resources are read-only to ordinary principal sessions.
- PaymentWebhookEvent, UserIdentity and RateLimitBucket are system-level records and are not tenant-filtered by the current ORM hook; their access must remain behind trusted service boundaries.

**Important verification boundary:** the above is the declared ORM/session policy, not proof that every raw SQL statement or every route follows it. Security acceptance must inspect raw SQL, bulk operations, relationship access and each endpoint's dependency chain.

## 4. Frontend, tests, migrations and CI

- Frontend package scripts expose `build`, `test:e2e` and `test:e2e:ui`; dependencies include React, TypeScript, Vite, Three.js, Monaco, Mermaid and Playwright/Axe.
- Backend dependencies include FastAPI, SQLAlchemy, Pydantic, Alembic, PostgreSQL driver, cryptography, document/PDF/image processing and pytest/httpx.
- CI workflow `.github/workflows/daily-os-ci.yml` runs backend compile, shell syntax checks, live Docker sandbox tests, scanned-PDF OCR checks, backend + SQLite migration tests, PostgreSQL migration integration, frontend UX contract checks, Playwright acceptance and production build.
- Migration files are the schema authority; application lifespan calls Alembic upgrade to head.
- Prior recorded baseline (from earlier verified run; not rerun by this inventory commit): backend 330 passed / 4 skipped; SQLite migration suite 5 passed; frontend production build passed. The npm audit previously reported two low-severity advisories involving the KaTeX dependency path. Re-run CI and dependency audit on the current feature head before acceptance.

## 5. Confirmed gaps and risk register

| Priority | Finding | Required action / acceptance evidence |
|---|---|---|
| P0 | ORM scoping does not automatically prove raw SQL/bulk DML/route-level authorization safe. | Audit all SQL execution sites and every private router; add negative cross-principal tests for read, update, delete and child-parent access. |
| P0 | System-level tables (`PaymentWebhookEvent`, `UserIdentity`, `RateLimitBucket`) are outside tenant ORM filters by design. | Verify only trusted service paths can read/write them; test webhook replay and identity/token lifecycle boundaries. |
| P1 | Scheduler is in-process and started with application lifecycle. | Keep single-instance deployment constraint explicit or implement distributed lease/worker coordination before horizontal scaling. |
| P1 | Request body limits use explicit route-path classification for knowledge, Academy evidence and YouTube upload. | Compare all upload routes against classification; test boundary sizes and chunked transfer for every upload surface. |
| P1 | Several integrations and media workflows depend on real external credentials/runtime services. | Treat provider sandbox/live tests, deployment secrets, Docker/FFmpeg/Tesseract and browser/device verification as external release gates. |
| P1 | Existing frontend bundle includes substantial editor/visualization dependencies. | Track production bundle size and consider route-level lazy loading; do not remove features solely to silence warnings. |
| P2 | Community/marketplace is not established as a complete public multi-user product in the product spec. | Preserve local-first single-user scope until explicit product approval and threat model exist. |

## 6. Work-package sequencing

1. Repository recovery/inventory — this document establishes the source owners and initial risk register; runtime route enumeration and full SQL/endpoint audit continue in Part 2.
2. Identity/security — close P0 authorization and tenant-isolation findings before broader feature work.
3. Database architecture — verify all migrations and constraints on SQLite and PostgreSQL, then backup/restore.
4. Feature registry — reconcile the 22-phase endpoint, router ownership and capability health contracts.
5–14. AI, Companion, Memory, Academy, Arena, Productivity, Creator/Media, Learn & Earn, Knowledge/Community — implement against product acceptance journeys, not isolated endpoint counts.
15. Infrastructure/CI/CD — verify release gates, rollback, observability, operational controls and deployment evidence.

## 7. Inventory limitations

This is a source-backed architectural inventory, not a claim that all route handlers, frontend components, migrations, tests or raw SQL call sites have been exhaustively enumerated. Complete enumeration requires runtime OpenAPI export and repository-wide static scans, followed by tests. No code-level completion is claimed for packages 1–15 by this document alone.
