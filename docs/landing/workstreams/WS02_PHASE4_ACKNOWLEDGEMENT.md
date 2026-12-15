# Chat 02 — WS-02 Phase 4 Charter Acknowledgement

**Workstream:** WS-02 — Landing UI  
**Owner:** Chat 02  
**Decision:** ACKNOWLEDGED  
**Contract baseline:** Landing API / UI contracts v1.0.0  
**Phase:** 4 — Workstream execution chartering  
**Acknowledgement branch:** `feat/landing-ws02-phase4-ui-state`  
**Charter source:** `docs/landing/PHASE_4_WORKSTREAM_EXECUTION_PLANS.md`

## 1. Charter acknowledgement

Chat 02 accepts the WS-02 charter, scope, owned paths, prerequisites, deliverables, non-goals and acceptance criteria as written.

**Owned paths**
- `frontend/src/landing/ui/**`
- `frontend/src/styles/landing/**`

Changes to shared `App.tsx`, API transport, central route mounting, global styles or other protected/shared files require Chat 00 coordination and explicit review.

## 2. Existing implementation and branch mapping

| Existing PR | Contribution | Mapping |
|---|---|---|
| #38 | Design tokens and shared stylesheet | WS-02 design-system foundation; shared stylesheet overlap requires Phase 5 sequencing |
| #40 | Public landing route, shell and navigation | WS-02 public application architecture |
| #42 | Hero composition and landing-only Companion presentation adapter | WS-02 hero integration; WS-01 continues to own renderer internals |

Existing implementation branches remain unchanged:
- `feat/landing-phase1-design-system` — PR #38
- `feat/landing-phase2-architecture` — PR #40
- `feat/landing-phase3-hero-companion` — PR #42

These PRs remain open/unmerged on their existing bases. This acknowledgement does not retarget or merge them and does not imply all upstream dependencies are accepted.

## 3. Scope boundary with adjacent workstreams

- **WS-01 / Chat 01:** owns the Three.js renderer, GLB/model loading, animation, visemes and renderer lifecycle. WS-02 consumes its approved integration surface; it does not create or modify a second renderer.
- **WS-03 / Chat 03:** owns intelligence gateway, orchestration, authoritative task state and task/event transport. WS-02 renders validated server state and does not create a parallel task API or client-authoritative transitions.
- **WS-04 / Chat 04:** owns speech recognition, voice lifecycle, multilingual processing and speech events. WS-02 may provide controls and render states through Chat 04's adapter; it will not implement another speech-recognition adapter.
- **WS-05 / Chat 05:** exclusively owns capability discovery data, schema-driven capability cards, relevance/status/eligibility metadata and action affordances. WS-02 owns the landing shell and integration/presentation contract only; it will not duplicate the capability registry, card view-model logic or capability policy.
- **WS-06 / Chat 06:** owns guest/principal session identity and backend-enforced restrictions. WS-02 does not infer actor, permissions, quotas or eligibility from client state.
- **WS-07 / Chat 07:** owns cross-workstream conformance and acceptance test strategy. WS-02 supplies deterministic UI behavior and focused UI tests without replacing the QA workstream.

## 4. Dependencies and current readiness

The Phase 2 v1.0.0 contracts remain the baseline. The following prerequisites are acknowledged:
- Phase 1 public experience architecture and Phase 2 frontend state/API contracts.
- PR #38 design-system review and Phase 5 resolution of overlapping stylesheet ancestry.
- WS-01/03/04 interface coordination before connecting runtime state, voice or companion events.
- WS-05 capability metadata contract and WS-06 actor/session context before presenting eligibility-sensitive information.

Current repository evidence shows:
- PR #39 publishes the frozen v1.0.0 contract baseline, including API envelopes, task/event semantics, capability policy and frontend state-machine rules.
- PR #44 is an in-progress WS-03 implementation increment; its body explicitly says central route registration and capability invocation remain gated, and capability projection is currently empty.
- Chat 04's `feat/chat04-phase2-voice-runtime` branch contains an isolated speech-recognition adapter, but its implementation record says UI wiring and runtime acceptance remain pending.
- PR #37 has an automated GLB/browser proof-of-concept, but its model replacement/resource lifecycle and state/audio trust findings remain under review.

Accordingly, WS-02 acknowledges the interfaces but will not fabricate active task, capability or voice status. Runtime wiring must wait for the relevant producer contract/implementation and Chat 00 dependency sequencing.

## 5. Phase 4 owner declaration

1. [x] Accept WS-02 charter and owned path boundaries.
2. [x] Map current PRs/branches and identify their integration constraints.
3. [x] Confirm Phase 2 v1.0.0 remains the contract baseline.
4. [x] Confirm no out-of-scope ownership is being claimed.
5. [x] Record current blockers and dependencies.

**Out-of-scope authorization requested:** None.

**Current blockers:** Phase 5 must reconcile the existing stacked PR ancestry before combining runtime UI work with PR #38/#40/#42. WS-03 task-state/transport integration, WS-04 voice UI wiring, WS-05 capability metadata and WS-06 actor context remain producer-side dependencies.

**Decision:** Chat 02 / WS-02 charter acknowledged. This is an owner acknowledgement and repository mapping deliverable, not runtime feature acceptance or Phase 4 master acceptance. No runtime code, shared styles, APIs, routes, auth, capability registry or other workstream files were modified.
