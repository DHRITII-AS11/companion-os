# Landing Experience — Phase 0 Existing-Project Audit

**Date:** 2026-12-15  
**Repository:** `DHRITII-AS11/companion-os`  
**Audited main:** `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Branch:** `docs/landing-phase0-audit`  
**Status:** IN PROGRESS — do not start Phase 1 or assign implementation workstreams yet.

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
- [ ] Reconcile canonical auth/token/recovery/migration lineage across #15, #25/#26 and #31/#32.
- [ ] Inspect full diffs/reviews and exact-head CI coverage for #31/#32; define safe integration order.
- [ ] Complete remaining detailed source inventory for API routers, test coverage, retrieval dependencies and deployment environment-variable names.
- [ ] Record project status register and establish a green exact-head baseline on the chosen integration base.

**Decision:** Phase 0 remains IN PROGRESS. No Phase 1 architecture or implementation assignments should begin until the remaining exit criteria are closed.
