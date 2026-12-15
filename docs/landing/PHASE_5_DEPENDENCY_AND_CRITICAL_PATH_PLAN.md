# Phase 5 — Dependency and Critical-Path Plan

**Status:** IN PROGRESS  
**Master owner:** Chat 00  
**Contract baseline:** Landing v1.0.0 at Phase 2 accepted head `3632a55ceac6a88bedc436af09754bc01b23c719`  
**Phase 4:** ACCEPTED  
**Merge policy:** No implementation PR is merged during this phase. Owner approvals and independent review are reserved for the final approval pass.

## 1. Objective

Establish an evidence-based implementation order using existing PR bases, changed-file ownership, shared interfaces and runtime prerequisites. The plan sequences work without mass-retargeting branches, duplicating components or allowing one workstream to modify another's owned files.

## 2. Critical path

The implementation critical path is:

1. **Foundation slices:** establish stable WS-02 landing shell/design-system and WS-01 renderer integration surfaces while preserving existing workspace routes.
2. **Identity boundary:** WS-06 guest/principal actor resolution and server-enforced guest restrictions. Until this exists, WS-03 remains principal-only and guest operations fail closed.
3. **Intelligence/task runtime:** WS-03 task lifecycle, persistence/idempotency, cancellation/replay and safe model/retrieval pipeline. Chat 00 performs the single central router registration in `backend/app/main.py` as a separately reviewable integration change.
4. **Voice runtime:** WS-04 speech recognition adapter, transcript confirmation, locale handling, interruption and UI integration through the WS-04-owned adapter.
5. **Capability presentation:** WS-05 consumes trusted capability metadata/policy outcomes from WS-03; no frontend-invented capability permissions or direct arbitrary tool execution.
6. **End-to-end integration:** WS-02 composes producer-owned interfaces; WS-07 adds independent contract, negative-security and browser/backend E2E suites.
7. **Hardening:** durability, concurrency, privacy, accessibility, resilience, supported-device performance and release evidence.

## 3. Dependency matrix

| Workstream | Depends on | Can proceed now | Must wait for |
|---|---|---|---|
| WS-01 3D Companion | Phase 2 events; WS-02 stage; WS-04 speech/viseme contract | Finish existing renderer/model slice, lifecycle/resource fixes, GLB and adapter tests | Final UI/voice integration and device acceptance |
| WS-02 Landing UI | Phase 2 UI state/API; WS-01 renderer; WS-03 task state; WS-04 voice; WS-05 cards; WS-06 session | Design system, route shell, responsive layout and static/fail-closed presentation | Live data wiring for each producer until its interface is available |
| WS-03 Intelligence | Phase 2 API/policy/events; WS-06 actor context; Chat 00 gateway registration; canonical agent runtime | Principal-only gateway, schema validation, actor-scoped retrieval, fail-closed capability protocol, durability fixes | Guest operations until WS-06 resolver accepted; capability execution until registry/policy seam is authorized |
| WS-04 Voice | Phase 2 event semantics; WS-02 controls; WS-03 response turns; WS-01 visemes; WS-06 consent | Isolated recognition adapter, deterministic unit/browser tests, locale/error handling | Integrated UI/turn lifecycle and device microphone/language acceptance |
| WS-05 Capability Cards | Phase 2 capability schema; WS-03 trusted registry/policy metadata; WS-02 design system | Define card view-model adapter and schema tests against frozen v1.0.0 | Live capability data until WS-03 publishes trusted projection |
| WS-06 Guest/Auth | Phase 2 identity/audit; Chat 00 gateway; WS-03 actor context; WS-02 session UI | Identity architecture and isolated guest-session implementation design | Landing operations until resolver/authorization interface is integrated |
| WS-07 Integration/QA | Frozen schemas; producer testable slices | Schema fixture pinning, reusable conformance harness, negative test specifications | Full E2E until producers expose stable integrated interfaces |

## 4. Existing PR lineage and overlap controls

| PR | Workstream | Known base / relation | Integration constraint |
|---|---|---|---|
| #37 | WS-01 Phase 1 | Based on Phase 2 contracts branch | Changes protected shared renderer and CI workflow; resolve findings before integration. |
| #49 | WS-01 Phase 2 | Stacked on #37 | Do not integrate independently of #37; preserve rig/GLB contract. |
| #38 | WS-02 design system | Existing design-system branch | Shared stylesheet overlap; sequence before landing shell styling. |
| #40 | WS-02 landing shell | Existing landing architecture branch | Preserve route/bootstrap ownership; central App/router changes require Chat 00 coordination. |
| #42 | WS-02 hero | Stacked on existing landing architecture branch | Consumes WS-01 renderer; do not fork renderer lifecycle. |
| #44 | WS-03 intelligence | Based on Phase 2 contracts branch | Chat 00 owns central router registration; current implementation limitations are tracked below. |
| #47 | WS-04 voice runtime | Branch `feat/chat04-phase2-voice-runtime` | Chat 04-exclusive speech ownership; fetched head must be used for CI checks. |
| #48 | WS-02 Phase 4 acknowledgement | Documentation branch | Governance evidence only; not runtime UI dependency. |
| #50/#52 | WS-06 audit/architecture | Chat 06 Phase 0 → Phase 1 stack | Architecture only; no guest runtime acceptance. |
| #51 | WS-07 QA architecture | Chat 07 Phase 1 branch | Harness/schema mapping; full producer E2E follows stable slices. |

Exact merge-base/commit ancestry must be re-fetched immediately before any branch-combination operation. No branch retargeting or merge is authorized by this plan.

## 5. Known critical blockers to resolve during implementation

### WS-03
- Existing simultaneous duplicate submissions are not yet protected by a database-atomic idempotency constraint.
- Current in-process worker lacks durable queue/crash recovery.
- Conversation/history pagination and durable audit projection remain incomplete.
- Full normative schema conformance, lifecycle/cancellation/race tests and adversarial prompt-injection tests remain required.
- Router is not registered in `backend/app/main.py`; Chat 00 owns the single registration change.
- Capability execution stays disabled/fail-closed until canonical registry owner, typed invocation seam and policy/approval behavior are verified.

### WS-04
- PR #47 current fetched head is `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`; its description's earlier SHA must not be used as current evidence.
- Exact-head CI, UI wiring, transcript confirmation and browser/device microphone/language acceptance remain to be demonstrated.

### WS-01
- Resolve the five software findings recorded in PR #37: interrupt/task-state projection separation; trusted audio URL origin; deterministic GLTF replacement/disposal and callback ordering; playback rejection fallback/degraded signal; strict envelope timestamp/order validation.
- Physical device/performance and visual identity sign-off remain final gates.

### WS-06
- Guest identity/session issuance, expiry, revocation, quotas and actor resolver are not yet evidenced as implemented.
- Guest A0 remains informational-only; no private retrieval, principal resources or mutations.
- Public onboarding must not expose administrative master credentials.

### WS-07
- Build independent tests from pinned Phase 2 v1.0.0 schemas.
- Distinguish schema-fixture/harness readiness from actual runtime E2E execution; no test pass is claimed until run on an exact integrated head.

## 6. Execution order and phase gates

| Order | Slice | Lead | Exit evidence |
|---|---|---|---|
| 5.1 | Confirm exact PR heads/bases and resolve WS-01/02 branch ancestry and file overlaps | Chat 00 + WS-01/02 | Current head/base SHA matrix and conflict-free integration sequence |
| 5.2 | Complete WS-06 actor resolver contract/runtime foundation | Chat 06 | Trusted server actor context, guest A0 deny matrix, principal compatibility tests |
| 5.3 | Harden WS-03 task/runtime persistence and lifecycle | Chat 03 + Chat 00 | Atomic idempotency, durable execution/recovery strategy, schema and ownership tests |
| 5.4 | Complete WS-04 voice adapter/UI handshake | Chat 04 + Chat 02 | Confirmed transcript submission, interrupt/fallback tests, exact-head CI |
| 5.5 | Implement WS-05 capability-card projection | Chat 05 + Chat 03 | Schema-driven cards from trusted metadata; no client authority |
| 5.6 | Integrate public UI with producer interfaces | Chat 02 | Responsive accessible UI with server-authoritative states |
| 5.7 | Run WS-07 cross-workstream conformance and E2E | Chat 07 | Exact integrated SHA, test matrix and negative/security evidence |

These slices may be developed independently where ownership permits, but integration follows the dependency edges above. No phase is declared complete from a plan or PR existence alone.

## 7. Phase 5 acceptance criteria

- [x] Workstream dependency graph and producer/consumer edges recorded.
- [x] Current PR/branch relationships and shared-file overlap risks mapped from available repository evidence.
- [x] Critical runtime blockers and fail-closed constraints recorded.
- [x] Sequential implementation order and evidence-based exit gates defined.
- [ ] Exact current head/base SHA and merge-base audit for every active implementation PR.
- [ ] Phase 5 execution register updated with actual per-slice progress and verification evidence.
- [ ] Chat 00 Phase 5 acceptance after all dependency/mapping gaps above are resolved.

**Phase 5 remains IN PROGRESS. This plan authorizes dependency analysis and implementation sequencing only; it does not authorize merging PRs or activating capability execution.**
