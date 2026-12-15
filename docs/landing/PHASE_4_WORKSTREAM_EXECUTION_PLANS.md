# Phase 4 — Workstream Assignment and Execution Plans

**Status:** IN PROGRESS  
**Branch:** `docs/landing-phase4-workstream-plans`  
**Base:** Phase 3 accepted governance head `ba201028704b858923073c86a295af0e53fe9c0f`  
**Contract baseline:** Phase 2 v1.0.0  
**Master owner:** Chat 00  
**Merge policy:** This phase branch and all landing workstream PRs remain unmerged until final integration/release authorization.

## 1. Phase 4 objective

Convert the accepted architecture, frozen contracts, governance rules and ownership register into executable workstream charters. Each charter defines scope, ownership, dependencies, deliverables, non-goals, required evidence and acceptance gates. Workstreams may execute in parallel only after their own charter and prerequisites are understood.

Phase 4 does not implement landing runtime features and does not authorize any merge to `main`.

## 2. Repository baseline observed at Phase 4 start

Open landing-related PRs observed:
- #34 Phase 0 master audit
- #35/#37 WS-01 asset audit and technology architecture
- #36 Phase 1 master architecture
- #38 landing design system
- #39 Phase 2 contracts
- #40 public landing application architecture
- #41 WS-03 intelligence Phase 0 audit
- #42 public hero companion integration
- #43 Phase 3 governance
- #44 WS-03 intelligence gateway Phase 1

Relevant active branches observed:
- `docs/landing-phase0-audit`
- `docs/landing-phase1-architecture`
- `docs/landing-phase2-contracts`
- `docs/landing-phase3-git-governance`
- `feat/landing-phase1-design-system`
- `feat/landing-phase2-architecture`
- `feat/landing-phase3-hero-companion`
- `feat/landing-voice-multilingual`
- `feat/landing-voice-phase1-contract-alignment`
- `feat/landing-ws03-intelligence-gateway`

These are observed repository items, not proof that their runtime behavior is accepted. Existing PR bases and dependency topology must be preserved until Phase 5 dependency analysis; do not mass-retarget or merge them during Phase 4.

## 3. Workstream execution charters

### WS-01 — Chat 01: 3D Companion

**Owned scope:** Avatar asset pipeline, GLB manifest/quality, animation and viseme integration, landing companion presentation adapter.  
**Owned paths:** `frontend/src/landing/companion3d/**`, `assets/landing-companion/**`; coordinate before changing shared `frontend/src/components/Companion3D.tsx`.  
**Prerequisites:** Accepted WS-01 Phase 0 audit and Phase 1 architecture; Phase 2 v1.0.0 event/interaction contracts; coordination with WS-02 and WS-04.  
**Deliverables:**
1. Reuse-first asset and renderer integration; document the selected asset and fallback behavior.
2. Typed adapter for companion state, animation, visemes and speech events.
3. Loading, reduced-motion, failure and disposal behavior.
4. Browser/device evidence for rendering, animation, performance and accessibility-relevant motion behavior.
**Non-goals:** New renderer, duplicate Character Studio, voice transport implementation, model/agent execution.  
**Acceptance:** Exact-head build/tests; asset licensing/provenance recorded; no leaked WebGL resources; deterministic fallback; event contract conformance; browser evidence on supported target devices.

### WS-02 — Chat 02: Landing UI

**Owned scope:** Public landing shell, responsive layout, design-system integration, interaction surfaces and UI state presentation.  
**Owned paths:** `frontend/src/landing/ui/**`, `frontend/src/styles/landing/**`. Shared `App.tsx`, API transport and central route mount require WS-00 coordination.  
**Prerequisites:** Phase 1 public experience architecture, Phase 2 frontend state machine/API contracts, design-system PR #38 review and WS-01/03/04 interface coordination.  
**Deliverables:**
1. Public route shell and responsive page composition without replacing authenticated workspace navigation.
2. Accessible interaction surfaces and state rendering for idle, listening, processing, streaming, confirmation, error and recovery.
3. Typed integration points for companion, voice, capabilities and task/event stream.
4. Loading, empty, offline, timeout and retry states.
**Non-goals:** Backend authorization, agent execution, independent API/token client, avatar renderer.  
**Acceptance:** Production build, responsive/browser checks, keyboard and screen-reader checks, visual acceptance evidence, contract conformance and regression checks for existing workspace routes.

### WS-03 — Chat 03: AI Intelligence and Agent Orchestration

**Owned scope:** Landing intelligence gateway, orchestration/planning adapters, schema-validated model interface and principal-scoped retrieval integration.  
**Owned paths:** `backend/app/landing/intelligence/**`, `backend/app/landing/orchestration/**`. Reuse existing `agent_runtime.py`, `agent_tools.py`, `llm.py`, `knowledge_library.py`.  
**Prerequisites:** Accepted Chat 03 Phase 0 audit; Phase 2 v1.0.0 API, capability/policy, identity, model/retrieval and event contracts; coordination with WS-06 for actor context and WS-00 for gateway/route integration.  
**Deliverables:**
1. Versioned landing intelligence adapter; no second model client or autonomous tool executor.
2. Structured intent/plan/result schemas and deterministic validation.
3. Server-authoritative capability allow-list and policy handoff to canonical execution runtime.
4. Actor-scoped retrieval before context assembly, provenance and untrusted-content handling.
5. Timeouts, cancellation, idempotency, traceability and safe failure behavior.
**Non-goals:** Replacing canonical agent runtime, changing shared schemas unilaterally, owning UI/voice/3D/auth core.  
**Acceptance:** Unit/integration tests for schema rejection, policy denial, actor isolation, prompt-injection boundaries, cancellation/timeouts, replay/idempotency and exact-head CI.

### WS-04 — Chat 04: Voice and Multilingual Speech

**Owned scope:** Voice session/controller, speech input/output adapters, typed speech events and UI bridge.  
**Owned paths:** `frontend/src/landing/voice/**`, `backend/app/landing/voice/**`.  
**Prerequisites:** Chat 04 Phase 0 accepted; Phase 2 speech/event/identity contracts; coordinate with WS-01 for visemes, WS-02 for voice controls/states, WS-03 for response-turn lifecycle and WS-06 for consent/guest permissions.  
**Deliverables:**
1. Explicit voice lifecycle and permission/consent UX.
2. Speech recognition/synthesis adapters using existing browser capabilities where appropriate.
3. Typed turn, transcript, partial/final, interruption and error events.
4. Multilingual locale handling, fallback and unsupported-browser behavior.
5. Privacy controls for microphone use, transcript retention and revocation.
**Non-goals:** Owning avatar renderer, redefining shared event schemas, hidden recording or independent task state.  
**Acceptance:** Browser matrix, permission denial/revocation, interruption, multilingual and fallback tests; no audio/transcript retention beyond disclosed policy; exact-head CI.

### WS-05 — Chat 05: Dynamic Capability Cards

**Owned scope:** Capability discovery presentation, typed card rendering, status and action affordances.  
**Owned paths:** `frontend/src/landing/capabilities/**`.  
**Prerequisites:** Phase 2 capability schemas and policy contract; WS-03 server registry/policy interface; WS-02 design system and interaction states.  
**Deliverables:**
1. Schema-driven capability card view models from trusted server metadata.
2. Intent-aware discovery and relevance presentation without claiming unavailable capabilities.
3. Status, eligibility, confirmation-required and unavailable states.
4. Accessible responsive cards and clear action outcomes.
**Non-goals:** Backend registry/policy ownership, client-side authorization, invented/fake capabilities or direct arbitrary tool invocation.  
**Acceptance:** Schema validation, stale/unavailable metadata handling, no client-authoritative permissions, accessibility/responsive tests and exact-head CI.

### WS-06 — Chat 06: Guest and Principal Identity

**Owned scope:** Landing guest-session lifecycle, identity adapter, guest/principal session UX and backend-enforced guest restrictions.  
**Owned paths:** `backend/app/landing/identity/**`, `frontend/src/landing/session/**`. Existing principal auth/security core is protected and requires explicit review/coordination.  
**Prerequisites:** Phase 2 identity/audit/API contracts; WS-00 gateway; WS-03 actor-context integration; WS-02 session UX.  
**Deliverables:**
1. Opaque guest-session issuance, expiry, revocation and abuse controls.
2. Strict guest/principal actor resolution and server-side authorization on every protected operation.
3. Guest A0 informational-only policy; no private memory/retrieval, principal resources, mutations, payments, external communications, account/security operations or conversion.
4. Principal session integration reusing existing token/auth infrastructure; no master credential in browser.
5. Audit events, ownership checks, token expiry/recovery and browser acceptance evidence.
**Non-goals:** New principal token format, self-service signup/account conversion unless contract change approved, client-only authorization.  
**Acceptance:** Negative authorization matrix, nested-resource ownership tests, guest expiry/revocation/replay tests, browser session tests, secret scanning and exact-head CI.

### WS-07 — Chat 07: Integration and QA

**Owned scope:** Cross-workstream conformance, end-to-end test strategy, integration evidence and release-readiness test reporting.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**`.  
**Prerequisites:** Phase 2 schemas and workstream interface declarations; testable slices from WS-01 through WS-06; Chat 00 dependency plan.  
**Deliverables:**
1. Contract conformance suites for API, events, task state, identity and capability metadata.
2. Cross-workstream browser and backend end-to-end scenarios.
3. Accessibility, responsive, resilience and regression suites.
4. Security/authorization test evidence coordinated with WS-06 and WS-03.
5. Exact-head test reports and a traceable acceptance matrix.
**Non-goals:** Implementing another workstream's production modules, weakening tests to make CI green, certifying untested devices or deployments.  
**Acceptance:** Traceable requirement-to-test mapping, deterministic tests, negative cases, no unexplained skips, reproducible CI evidence and explicit limitations.

## 4. Cross-workstream interface agreements

| Interface | Producer | Consumer(s) | Coordination requirement |
|---|---|---|---|
| Companion state/animation/speech events | WS-01 | WS-02, WS-04 | Shared event names and payloads remain Phase 2 contract governed. |
| UI state and interaction shell | WS-02 | WS-01, WS-04, WS-05, WS-06 | UI displays server-authoritative state; no client policy decisions. |
| Intelligence plan/result and task events | WS-03 | WS-02, WS-04, WS-05, WS-07 | Canonical agent runtime and server policy remain authoritative. |
| Speech session/transcript/turn events | WS-04 | WS-01, WS-02, WS-03 | Explicit consent and interruption semantics. |
| Capability metadata/policy outcome | WS-03 | WS-05, WS-02 | Trusted server registry; presentation cannot grant permission. |
| Actor/session context | WS-06 | WS-00, WS-03, WS-02, WS-04 | Actor identity resolved and authorized server-side. |
| Conformance/acceptance evidence | WS-07 | All workstreams, WS-00 | Tests validate contracts; they do not replace owner acceptance. |

## 5. Workstream execution rules

1. Each workstream maintains one primary implementation owner and stays within Phase 3 file ownership.
2. Every runtime PR names the workstream, owner, base/dependencies, Phase 2 contract v1.0.0, exact head SHA and CI evidence.
3. No shared schema, central route, API transport, auth core or protected file changes without Chat 00 coordination.
4. Reuse existing platform modules; any proposed new runtime/service requires a written gap and architecture decision first.
5. Workstream acceptance is separate from CI success and from merge authorization.
6. No PR is merged to `main` during implementation.
7. Workstreams must report blockers and external requirements rather than silently changing another workstream's scope.

## 6. Phase 4 acceptance criteria

- [x] Seven workstream scopes, owners, boundaries and paths are documented.
- [x] Dependencies and cross-workstream interfaces are documented.
- [x] Deliverables, non-goals and measurable acceptance criteria are defined per workstream.
- [ ] Each workstream owner/chat acknowledges its charter and confirms no ownership conflict.
- [ ] Each active workstream maps its current PR/branch to the charter and lists deviations.
- [ ] Chat 00 reconciles any conflicts and records final Phase 4 acceptance.

**Phase 4 remains IN PROGRESS until owner acknowledgements and active-branch mapping are recorded.**

## 7. Phase 5 entry condition

After Phase 4 acceptance, Chat 00 will construct a dependency graph from actual PR bases, changed files, shared interfaces and runtime prerequisites. Phase 5 will not assume that PR numbering or the current branch topology represents a valid merge order.
