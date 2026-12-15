# Phase 4 — Workstream Assignment and Execution Plans

**Status:** ACCEPTED  
**Branch:** `docs/landing-phase4-workstream-plans`  
**Base:** Phase 3 accepted governance head `ba201028704b858923073c86a295af0e53fe9c0f`  
**Contract baseline:** Phase 2 v1.0.0  
**Master owner:** Chat 00  
**Approval policy:** Owner approvals, independent reviews and merge authorization are deferred to the final approval pass. This phase records executable charters and ownership boundaries; it does not accept runtime implementations or authorize merges.

## 1. Phase 4 objective

Convert the accepted architecture, frozen contracts and repository governance into executable workstream charters. Each charter defines scope, ownership, dependencies, deliverables, non-goals and measurable acceptance criteria.

## 2. Repository baseline

The active PR/branch inventory and changed-file ownership mapping are recorded in `WORKSTREAM_EXECUTION_REGISTER.md`. The mapping preserves existing PR ancestry and records WS-05 as not yet started rather than inventing an implementation branch. PR presence is not runtime acceptance evidence.

## 3. Workstream execution charters

### WS-01 — Chat 01: 3D Companion
**Owned scope:** Avatar asset pipeline, GLB manifest/quality, animation and viseme integration, landing companion presentation adapter.  
**Owned paths:** `frontend/src/landing/companion3d/**`, `assets/landing-companion/**`; coordinate before changing shared `frontend/src/components/Companion3D.tsx`.  
**Dependencies:** Phase 2 v1.0.0; WS-02 presentation; WS-04 speech/viseme interface.  
**Deliverables:** Reuse-first asset/renderer integration; typed companion event adapter; loading, reduced-motion, failure and disposal behavior; browser/device evidence.  
**Non-goals:** New renderer, duplicate Character Studio, voice transport, model/agent execution.  
**Acceptance:** Exact-head tests; asset provenance; deterministic fallback; no WebGL resource leaks; event conformance; supported-device evidence.

### WS-02 — Chat 02: Landing UI
**Owned scope:** Public landing shell, responsive layout, design-system integration and UI state presentation.  
**Owned paths:** `frontend/src/landing/ui/**`, `frontend/src/styles/landing/**`. Shared `App.tsx`, API transport and central route mount require Chat 00 coordination.  
**Dependencies:** Phase 2 frontend state/API contracts; WS-01/03/04 interfaces; WS-05 card metadata; WS-06 session context.  
**Deliverables:** Public route shell; accessible responsive interactions; typed companion/voice/capability/task integration; loading, empty, offline, timeout and retry states.  
**Non-goals:** Backend authorization, agent execution, independent API/token client, avatar renderer.  
**Acceptance:** Production build, responsive/browser, keyboard/screen-reader, visual, contract and existing-workspace regression evidence.

### WS-03 — Chat 03: AI Intelligence and Agent Orchestration
**Owned scope:** Landing intelligence gateway, orchestration/planning adapters, schema-validated model interface and principal-scoped retrieval.  
**Owned paths:** `backend/app/landing/intelligence/**`, `backend/app/landing/orchestration/**`. Reuse `agent_runtime.py`, `agent_tools.py`, `llm.py`, `knowledge_library.py`.  
**Dependencies:** Phase 2 API/policy/identity/model/retrieval/event contracts; WS-06 actor context; Chat 00 gateway integration.  
**Deliverables:** Versioned Landing adapter; structured intent/plan/result validation; server-authoritative capability allow-list and policy handoff; actor-scoped retrieval; timeout, cancellation, idempotency and safe failure.  
**Non-goals:** Replacing canonical agent runtime, unilateral schema changes, UI/voice/3D/auth core.  
**Acceptance:** Schema rejection, policy denial, actor isolation, prompt-injection, cancellation, replay/idempotency and exact-head CI tests.

### WS-04 — Chat 04: Voice and Multilingual Speech
**Owned scope:** Voice session/controller, speech input/output adapters, typed speech events and UI bridge.  
**Owned paths:** `frontend/src/landing/voice/**`, `backend/app/landing/voice/**`; existing Chat 04 adapter ownership is exclusive.  
**Dependencies:** Phase 2 speech/event/identity contracts; WS-01 visemes; WS-02 controls; WS-03 response-turn lifecycle; WS-06 consent/guest permissions.  
**Deliverables:** Explicit permission/consent UX; speech adapters; typed transcript/turn/interruption/error handling; locale fallback; privacy and revocation controls.  
**Non-goals:** Avatar renderer, unilateral event schema changes, hidden recording or independent task state.  
**Acceptance:** Browser matrix, permission denial/revocation, interruption, multilingual/fallback and disclosed-retention tests; exact-head CI.

### WS-05 — Chat 05: Dynamic Capability Cards
**Owned scope:** Capability discovery presentation, typed card rendering, status and action affordances.  
**Owned paths:** `frontend/src/landing/capabilities/**`.  
**Dependencies:** Phase 2 capability schemas/policy; WS-03 trusted metadata; WS-02 design system.  
**Deliverables:** Schema-driven card view models; truthful discovery/relevance; eligibility/confirmation/unavailable states; accessible responsive cards.  
**Non-goals:** Backend registry/policy, client authorization, invented capabilities or direct arbitrary tool invocation.  
**Acceptance:** Schema validation, stale metadata handling, no client-authoritative permissions, accessibility/responsive tests and exact-head CI.

### WS-06 — Chat 06: Guest and Principal Identity
**Owned scope:** Landing guest-session lifecycle, identity adapter, guest/principal UX and backend-enforced guest restrictions.  
**Owned paths:** `backend/app/landing/identity/**`, `frontend/src/landing/session/**`; principal auth/security core remains protected.  
**Dependencies:** Phase 2 identity/audit/API contracts; Chat 00 gateway; WS-03 actor context; WS-02 session UX.  
**Deliverables:** Opaque guest issuance/expiry/revocation; trusted actor resolution; guest A0 informational-only policy; reuse principal auth; audit and ownership checks.  
**Non-goals:** New principal token format, unapproved self-service signup/conversion, client-only authorization.  
**Acceptance:** Negative authorization matrix, nested ownership, expiry/revocation/replay, browser session, secret scanning and exact-head CI.

### WS-07 — Chat 07: Integration and QA
**Owned scope:** Cross-workstream conformance, end-to-end test strategy, integration evidence and release-readiness test reporting.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**`.  
**Dependencies:** Phase 2 schemas, workstream interfaces, testable WS-01–06 slices and Chat 00 dependency plan.  
**Deliverables:** API/event/task/identity/capability conformance; cross-workstream browser/backend E2E; accessibility/resilience/regression; security tests; exact-head reports.  
**Non-goals:** Production modules owned by other workstreams, weakened tests, unsupported device/deployment certification.  
**Acceptance:** Traceable requirement-to-test mapping, deterministic negative cases, no unexplained skips and reproducible CI evidence.

## 4. Cross-workstream interface agreements

| Interface | Producer | Consumer(s) | Rule |
|---|---|---|---|
| Companion state/animation/speech events | WS-01 | WS-02, WS-04 | Phase 2 names/payloads govern. |
| UI state and interaction shell | WS-02 | WS-01, WS-04, WS-05, WS-06 | UI renders server-authoritative state. |
| Intelligence plan/result and task events | WS-03 | WS-02, WS-04, WS-05, WS-07 | Canonical runtime and policy remain authoritative. |
| Speech session/transcript/turn events | WS-04 | WS-01, WS-02, WS-03 | Explicit consent/interruption semantics. |
| Capability metadata/policy outcome | WS-03 | WS-05, WS-02 | Trusted server registry; presentation grants no permission. |
| Actor/session context | WS-06 | Chat 00, WS-03, WS-02, WS-04 | Actor resolved and authorized server-side. |
| Conformance/acceptance evidence | WS-07 | All workstreams, Chat 00 | Tests validate contracts; do not imply approvals. |

## 5. Execution rules

1. One primary owner per workstream; honor Phase 3 file ownership.
2. Runtime PRs record dependencies, v1.0.0 baseline, exact head and CI evidence.
3. Shared schema, central route, API transport, auth core and protected files require Chat 00 coordination.
4. Reuse existing modules; justify any new runtime/service before implementation.
5. Implementation, technical acceptance, independent review, owner approval and merge authorization are distinct gates.
6. No PR merges to `main` during implementation.
7. Workstreams report blockers rather than editing another workstream's scope.

## 6. Phase 4 acceptance

- [x] Seven workstream scopes, owners, boundaries, deliverables, non-goals and criteria documented.
- [x] Cross-workstream interfaces and dependencies documented.
- [x] Active PR/branch inventory mapped and overlaps recorded.
- [x] Chat 00 integration decisions recorded for WS-03.
- [x] Existing branch ancestry preserved.
- [x] Exact-head GitHub Actions verification passed on the latest register commit.
- [x] Owner approvals and independent reviews explicitly deferred to the final approval pass.

**Phase 4 is ACCEPTED as planning and repository-mapping work. Runtime implementation acceptance and merge authorization remain outstanding.**

## 7. Phase 5 entry

Phase 5 constructs a dependency graph from actual PR bases, changed files, shared interfaces and runtime prerequisites. It must preserve ownership boundaries and avoid mass-retargeting or merging branches.
