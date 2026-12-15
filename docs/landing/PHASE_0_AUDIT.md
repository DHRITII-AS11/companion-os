# Landing Experience — Phase 0 Existing-Project Audit

**Date:** 2026-12-15  
**Repository:** `DHRITII-AS11/companion-os`  
**Audited main:** `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Branch:** `docs/landing-phase0-audit`  
**Status:** ACCEPTED — existing-project audit deliverable complete; implementation remains subject to Chat 00 coordination.

## Executive result

The repository already contains a substantial Companion OS workspace. The audited mainline does **not** contain a separate Living Intelligence landing experience. The correct strategy is to reuse and integrate existing components rather than rebuild the avatar, agent, RAG or authentication foundation.

Stack: React 19, TypeScript, Vite, Three.js, Monaco and Mermaid; FastAPI/Python; SQLAlchemy/Alembic; SQLite locally and PostgreSQL in production; Cloudflare Workers frontend configuration; Render API configuration; GitHub Actions CI.

## Existing capability inventory

| Area | Existing source | Finding |
|---|---|---|
| Workspace frontend | `frontend/src/App.tsx`, components under `frontend/src/components/` | Authenticated workspace shell and domain navigation; not the requested public landing shell. |
| 3D companion | `frontend/src/components/Companion3D.tsx` | Three.js renderer, procedural fallback, GLB loading, AnimationMixer, blink/morph/viseme support. Reuse. |
| Character authoring | `backend/app/character_studio/`, `assets/blender/create_companion.py` | Blender starter generator, Character Studio APIs and viewer. Final bespoke sculpt and target-browser visual QA are not accepted. |
| Agent runtime | `backend/app/agent_runtime.py`, `agent_tools.py`, `docs/AGENTS.md` | Specialist registry, tool allowlists, plans, checkpoints, audit records and explicit confirmation. Bounded, synchronous in-process execution; no arbitrary shell/filesystem/network/payment/publishing/deployment. |
| Companion intelligence | `backend/app/companion_intelligence.py`, `services.py` | Versioned knowledge pack, intent routing, context carry-forward and optional model-assisted responses. |
| Model inference | `backend/app/llm.py`, `backend/app/config.py` | Optional OpenAI-compatible structured JSON/vision inference when credentials/model/base URL are configured; HTTPS validation and bounded token arguments. |
| RAG / knowledge | `backend/app/knowledge_library.py`, Knowledge Library UI | Document ingestion, chunking, retrieval/tutoring workflows and OCR. Landing corpus, grounding evaluation, attribution and freshness policy remain to be specified. |
| Voice | Browser speech APIs + `Companion3D.tsx` | Speech recognition/synthesis, interruption and viseme coordination. Not continuous full-duplex neural VAD or a dedicated streaming voice transport. |
| Authentication | `frontend/src/AuthGate.tsx`, `backend/app/auth_routes.py`, `backend/app/security.py` | Principal provisioning/token foundations exist. Full public guest-to-account conversion and context-preserving onboarding are not demonstrated on audited main. |
| Persistence | `backend/app/models.py`, Alembic migrations | Reuse schema and migration discipline; guest identity/session/quota model still needs design. |
| Deployment | `frontend/wrangler.jsonc`, `render.yaml` | Workers frontend and Render API configuration exist. Account-level config, secrets and production API acceptance remain external. |
| CI | `.github/workflows/daily-os-ci.yml` | Backend tests, SQLite/PostgreSQL migration checks, Docker/OCR live checks, Playwright browser/accessibility tests and frontend build. |

## AI capability boundary

The current system supports **provider inference + retrieval/knowledge augmentation + deterministic orchestration**. The optional model adapter calls an OpenAI-compatible chat-completions endpoint and supports structured JSON/vision output.

No first-party foundation-model training/fine-tuning pipeline, dataset curation/versioning, training-run registry, LoRA/PEFT workflow, model evaluation/rollback pipeline or production model-serving fleet was identified in the audited source inventory. Prompt/knowledge-pack updates must not be described as model training. A cross-provider model registry/router and centralized token/cost telemetry are not yet established for the landing experience.

The Agent Runtime is an approval-first bounded tool system. It is not unrestricted autonomous execution. Landing UX must map actions to registered tools, permissions, confirmation and verified tool results.

## 3D and voice limitations

`docs/COMPANION_3D.md` documents a Blender starter generator and GLB runtime, but says target-machine inspection of the exported model, weight painting, deformation, clips and browser playback is still required; the starter is not a final bespoke sculpt. Voice support is browser-dependent and does not constitute a continuous full-duplex streaming stack.

## Open pull-request topology

Nine open PRs were identified:

| PR | Head → base | Scope / current concern |
|---|---|---|
| #33 | `feat/android-acceptance-foundation` → `main` | Android foundation. Latest Android CI failed at `android-actions/setup-android@v3`; Gradle assembly skipped. Backend CI passed. |
| #32 | `feature/p0-foundations-completion` → `feature/companion-os-modular-platform` | P0 identity/AI context/memory. Exact head `ee1fd3a` has two successful CI runs. Draft child of #31, not direct-to-main. |
| #31 | `feature/companion-os-modular-platform` → `main` | Draft, 185 commits / 66 files; broad platform hardening and many remaining acceptance gates. |
| #30 | `docs/verified-workers-launch-and-api-gate` → `main` | Draft deployment documentation. |
| #28 | `fix/cloudflare-workers-build-config` → `fix/round-1-auth-recovery-hardening` | Child deployment PR on auth-recovery branch. |
| #27 | `docs/readme-hosted-app-entrypoint` → `main` | Non-draft README change; base SHA is stale. |
| #26 | `fix/round-1-auth-recovery-hardening` → `feat/stage-2-mainline-integration` | Draft child of #25; physical Android and deployment acceptance remain. |
| #25 | `feat/stage-2-mainline-integration` → `main` | Draft; base SHA is stale; physical-device and independent security gates remain. |
| #15 | `feature/companion-id-phone-otp` → `main` | Draft and dirty; overlaps later auth implementation. |

Branch search returned 34 branches. PR #31/#32, #25/#26/#28 and #15 contain nested/overlapping histories and overlapping auth, migration, CI and frontend-auth files. A canonical auth/migration lineage and explicit integration order are required. Do not merge drafts merely because a PR body claims tests passed.

## Landing gap analysis

| Requirement | Reusable foundation | Remaining work |
|---|---|---|
| Public landing UI | Existing React workspace and CSS | Separate public landing shell, route and responsive state system. |
| Holographic human | Three.js avatar and GLB pipeline | Final asset, landing staging/loading/fallback and device performance acceptance. |
| Agentic companion | Kernel chat + bounded Agent Runtime | Landing interaction gateway, task lifecycle, plan/execution/verification semantics. |
| Model routing | Single optional configured adapter | Model registry, task-based routing/fallback, health/capabilities, budgets and telemetry. |
| Grounded answers | Knowledge Library/RAG | Landing corpus, source attribution, retrieval evaluation and uncertainty behavior. |
| Voice | Browser speech + avatar visemes | Device/browser matrix, latency/interruption strategy and robust text fallback. |
| Dynamic capability cards | Existing workspace domains/APIs | Capability registry, state-driven cards, demo/action contracts and permission-aware rendering. |
| Guest trial | Principal/auth foundations | Ephemeral guest identity, server-side quotas, expiry, tool allowlists, abuse controls and conversion continuity. |
| Login/registration | Principal token and auth UI foundations; auth PRs open | Pick one canonical flow and reconcile migrations/PRs. |
| Workspace handoff | Existing workspace shell | Preserve intent, conversation and approved plan across authentication; E2E acceptance. |

## Phase 0 exit checklist

- [x] Repository identity, baseline SHA, stack and architecture inspected.
- [x] Frontend/backend/3D/agent/model/RAG/voice/auth/deployment/CI inventories inspected.
- [x] Reusable modules and important product boundaries recorded.
- [x] Open PRs, changed-file sets, head/base relationships and available CI evidence inventoried.
- [x] Reconcile the candidate auth/token/recovery/migration lineage across #15, #25/#26 and #31/#32; select #31 → #32 for subsequent integration review, without merging either PR.
- [x] Compare PR #31/#32 ancestry, changed-file inventories, scope declarations and exact-head workflow evidence; record the safe candidate order and unresolved acceptance gates. This is an integration-risk audit, not an independent line-by-line security approval.
- [x] Complete the detailed source inventory for API routers, test coverage, retrieval dependencies and deployment environment-variable names.
- [x] Record the project status register and verify the audited main baseline CI plus the audit branch's own workflow result.

**Decision:** Phase 0 audit deliverable is ACCEPTED. Phase 1 implementation may begin only after Chat 00 confirms shared architecture, branch ownership and dependency contracts.


## 9. Final reconciliation and Phase 0 exit decision (2026-12-15)

### Canonical auth/security integration lineage

The Git comparison confirms the following candidate lineage:

1. **PR #31** (`feature/companion-os-modular-platform`) is the broad P0/P1/P2/P3 platform-hardening foundation, directly based on current audited main. It changes the core API composition, auth routes, ORM/session security, principal ownership, migrations, database checks, payments and backup/restore.
2. **PR #32** (`feature/p0-foundations-completion`) is a strict child of #31: comparison reports 90 commits ahead and zero behind, with #31's exact head as its base. It adds the later principal SQL/session hardening, token expiry/revocation, browser auth acceptance, memory provenance and related tests.
3. Exact-head CI for #31's SHA `8dccf71dcff1b68689ee55fcf5f080cb18e2b46e` failed (two recorded workflow attempts).
4. Exact-head CI for #32's SHA `ee1fd3aae86ef66c9fe366b0efac0027bd6dcaec` passed (two successful workflow runs). Because #32 contains #31 as its ancestor, this is the strongest current candidate for a combined P0 security baseline; it does **not** mean #31 or #32 has been merged or independently accepted.
5. **PR #15** is a divergent older phone-OTP/email-password implementation (45 commits ahead and 91 behind main) with overlapping `auth_routes.py`, `AuthGate.tsx` and migration lineage. It is not selected as the canonical base.
6. **PR #25 → #26 → #28** is a separate trusted-device/recovery and Workers branch chain. It has overlapping auth UI, models, migrations and CI changes, so it is held as a separate proposal for selective review, not merged into the #31/#32 chain by assumption.
7. No PR is merged or retargeted by this audit. The #31 → #32 chain is the **selected candidate for subsequent integration review**, subject to full code review and acceptance gates. Phone OTP and trusted-device recovery remain product decisions / separately reviewed capabilities; they are not silently assumed to be part of the selected baseline.

### Auth product boundary confirmed from source

The audited `main` AuthGate signup calls `POST /api/v1/auth/principals` using a master provisioning credential. This is administrator-provisioned principal creation, not public self-service email/password registration. Therefore the landing guest-to-account journey must not expose the master credential or describe this flow as public signup. Guest conversion and a user-facing registration mechanism require a separately designed, backend-enforced flow.

### Detailed source inventory completed

- API composition in `backend/app/main.py` includes routers for Character Studio, Engineering Arena, Academy Workflows, Agent Runtime, Productivity, Incident Lab, Knowledge Library, Academy Intelligence/Content/Evidence/Performance/Generation, Intelligence Hub, Daily OS Intelligence/ML, Authentication, Business, Personal Analytics, Proactive and Security Operations. Core routes include kernel chat/conversations, memory CRUD/search, agents/missions, Academy paths/evidence, daily generation, analytics, integrations, Razorpay and Docker-gated engineering execution.
- Backend tests on main include Academy, agent plans/reliability, API, principal/authentication, character alignment, companion intelligence/evaluation, principal isolation, Daily OS adaptive/ML/migrations/privacy, Knowledge Library/OCR, memory, productivity, project forge, sandbox, schema migration, security, integrations and voice/creator workflows.
- The locked backend runtime includes FastAPI, SQLAlchemy, Alembic, Pydantic Settings, HTTPX, psycopg, cryptography, Pillow, PyMuPDF and pytesseract. Optional Knowledge Library dependencies are separately declared in `requirements-knowledge.txt`. No training framework or first-party fine-tuning stack appears in the locked runtime.
- Knowledge retrieval can use an optional local-only SentenceTransformer embedding model when installed/configured; otherwise retrieval falls back to BM25 lexical ranking. The embedding model is loaded with `local_files_only=True`; this is not a hosted vector database or managed embedding service.
- `backend/app/config.py` exposes environment settings for API/principal secrets and TTL, database, CORS/trusted hosts, scheduler, request/upload/rate limits, GitHub/Google/LinkedIn/Meta OAuth, OAuth state and token encryption, AI provider key/base URL/model/transcription model, Academy reviewer IDs, Tesseract, and Razorpay. Values are environment-backed; this audit records setting names only and does not read or disclose secret values.
- Frontend API transport centralizes HTTPS production API-base validation, bearer-token injection, request IDs, timeout handling and error normalization. AuthGate separately implements administrator-provisioned principal creation and access-token login; it is not public self-service signup.

### Baseline verification and release boundaries

- Current main SHA `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` has a successful GitHub Actions run `49260314967` (2026-12-14T10:00:48Z).
- This verifies the repository CI pipeline on that exact main SHA, not external production readiness.
- PR #33's backend CI passed on its head, but Android CI failed during Android SDK setup before Gradle assembly. Android acceptance is therefore still open and is not a Phase 0 blocker for the web landing architecture.
- The deployment configuration files exist, but this audit did not access Cloudflare/Render dashboards or production secrets, and does not certify the API deployment, live provider credentials, physical Android devices or independent security review.

### Final Phase 0 exit checklist

- [x] Repository identity, main SHA, stack and runtime architecture inspected.
- [x] Frontend, backend, API routers, domain modules and tests inventoried.
- [x] 3D, agent, inference, RAG, voice and auth capabilities and limits inspected.
- [x] Deployment configuration and environment setting names inspected without exposing secrets.
- [x] Open branches/PRs, changed files, ancestry, divergence and available exact-head CI evidence inspected.
- [x] Canonical candidate integration lineage selected and documented: #31 → #32; #15 and #25/#26/#28 held as overlapping alternatives for selective review.
- [x] Current main exact-head CI baseline verified green.
- [x] Public signup/guest boundary and agent/model/voice limitations documented.
- [x] Audit report committed to the dedicated audit branch and re-read from GitHub.

**Phase 0 — ACCEPTED (audit deliverable complete).** This acceptance means the existing-project audit and integration-risk register are complete. It does not accept the open PRs, merge code, certify external services, or declare the product production-ready. No Phase 1 implementation has been started in this phase.


## 10. Audit-branch exact-head verification and deployment boundary (2026-12-15)

- Audit PR #34 latest head: `115eb41df467eb960fd10046164d64fe536f2f3e` (audit report finalized in this commit).
- PR #34 changes exactly one file: `docs/landing/PHASE_0_AUDIT.md`; no application code, migrations, auth, CI configuration or deployment configuration is changed.
- The preceding audit commit `95b4abf9c31af04cf91de5119a753001392f4ead` had a successful **Daily OS backend CI** workflow. The latest report-only commit's **Daily OS backend CI** was still in progress at the time of this verification; do not treat it as passed until GitHub reports a completed success.
- Cloudflare's PR preview/build integration reported **Failed / Not deployed** for the documentation-only branch. This is an external deployment check, not the repository CI workflow and not a deployment acceptance criterion for a docs-only audit. No production deployment is claimed.
- PR #31 exact head `8dccf71dcff1b68689ee55fcf5f080cb18e2b46e`: latest recorded backend workflow failed; the PR remains draft and must not be treated as accepted.
- PR #32 exact head `ee1fd3aae86ef66c9fe366b0efac0027bd6dcaec`: recorded backend workflow succeeded; it is a strict 90-commit child of #31, remains draft and unmerged, and does not constitute independent security certification.
- Candidate integration order remains #31 → #32 for a later, separate integration/review workstream. Do not merge #32 without first resolving #31's failed exact-head CI and the external release gates documented in the respective PRs.

**Phase 0 final state: ACCEPTED.** Acceptance is limited to the repository audit, inventory and integration-risk record. It does not mean the candidate security PRs, external deployment, product runtime or Phase 1 implementation are accepted.
