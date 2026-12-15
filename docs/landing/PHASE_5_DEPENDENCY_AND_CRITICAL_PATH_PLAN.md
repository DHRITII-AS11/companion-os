# Phase 5 — Dependency and Critical-Path Plan

**Status:** ACCEPTED — DEPENDENCY GRAPH, PR ANCESTRY, OVERLAPS, BLOCKERS AND IMPLEMENTATION ORDER RECORDED  
**Master owner:** Chat 00  
**Contract baseline:** Landing v1.0.0 at Phase 2 accepted head `3632a55ceac6a88bedc436af09754bc01b23c719`  
**Phase 4:** ACCEPTED  
**Audit date:** 2026-12-15  
**Merge/approval policy:** Implementation proceeds phasewise. Owner approvals, independent reviews and merge authorization are deferred to the final approval pass. No PR is merged to `main` during implementation.

## 1. Objective and scope

Phase 5 establishes the evidence-based dependency graph and critical path using current GitHub PR head/base metadata, branch ancestry, changed-file overlaps, shared interfaces and runtime prerequisites. It records sequencing and integration constraints; it does not claim runtime work is complete and does not merge or retarget branches.

## 2. Critical path

1. **Foundation:** stabilize WS-02 design system/landing shell and WS-01 renderer/asset contract while preserving authenticated workspace routes.
2. **Identity boundary:** WS-06 implements guest/principal actor resolution and server-enforced guest restrictions. Until integrated, WS-03 remains principal-only and guest operations fail closed.
3. **Intelligence/task runtime:** WS-03 hardens task lifecycle, persistence/idempotency, cancellation/replay and safe model/retrieval pipeline. Chat 00 owns the single central router registration in `backend/app/main.py`.
4. **Voice runtime:** WS-04 owns speech recognition, transcript confirmation, locale/error handling and interruption. UI consumes its adapter; no duplicate speech adapter.
5. **Capability presentation:** WS-05 consumes trusted capability metadata/policy outcomes from WS-03; no frontend-invented capability permissions or arbitrary tool invocation.
6. **Experience composition:** WS-02 composes producer-owned interfaces and state.
7. **Independent integration QA:** WS-07 adds contract, negative-security and browser/backend E2E suites against an exact integrated SHA.
8. **Hardening/release preparation:** durability, concurrency, privacy, accessibility, resilience, supported-device performance and release evidence.

## 3. Dependency matrix

| Workstream | Depends on | May proceed independently | Integration gate |
|---|---|---|---|
| WS-01 3D Companion | Phase 2 events; WS-02 stage; WS-04 speech/viseme interface | GLB/model, renderer lifecycle, resource disposal, manifest and focused tests | WS-02/04 event integration and physical-device acceptance |
| WS-02 Landing UI | Phase 2 UI/API; WS-01 renderer; WS-03 task state; WS-04 voice; WS-05 cards; WS-06 session | Design system, route shell, responsive/static/fail-closed states | Live producer wiring only after producer interfaces are available |
| WS-03 Intelligence | Phase 2 API/policy/events; WS-06 actor context; Chat 00 router integration; canonical agent runtime | Principal-only gateway, schema validation, scoped retrieval, fail-closed capability protocol, persistence hardening | Guest operations wait for WS-06; capability execution remains disabled pending approved canonical registry/policy seam |
| WS-04 Voice | Phase 2 event semantics; WS-02 controls; WS-03 response turns; WS-01 visemes; WS-06 consent | Isolated recognition adapter, locale/error handling and deterministic tests | Transcript confirmation/UI/turn lifecycle and physical mic/language tests |
| WS-05 Capability Cards | Phase 2 capability schema; WS-03 trusted registry/policy projection; WS-02 design system | View-model adapter and schema tests using fixtures | Live cards require trusted server projection |
| WS-06 Guest/Auth | Phase 2 identity/audit; Chat 00 gateway; WS-03 actor context; WS-02 session UX | Identity architecture and isolated guest-session implementation | Protected Landing operations require trusted resolver and deny-by-default authorization |
| WS-07 Integration/QA | Frozen schemas; producer testable slices | Schema fixture pinning, conformance harness and negative-test specifications | Full E2E only after stable producer interfaces and integrated runtime exist |

## 4. Audited PR heads, bases and ancestry

The following values were fetched from GitHub PR metadata on 2026-12-15. Compare results are branch-ref comparisons at audit time; re-fetch before any future branch-combination operation.

| PR | Workstream | Head SHA | Base ref / base SHA | Compare / merge-base observation | Decision |
|---|---|---|---|---|---|
| #37 | WS-01 Phase 1 | `43389d7712d6e6d07060bd12caad2aef5f003251` | `docs/landing-phase2-contracts` / `3632a55ceac6a88bedc436af09754bc01b23c719` | Ref compare reported diverged; merge base `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`. | Verify branch/base ancestry before combining; protected renderer and CI workflow overlap requires Chat 00 coordination. |
| #38 | WS-02 design system | `26a40226e9f77d83af520871d406b8fc769069b0` | `main` / `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` | Ahead 3; merge base equals main base. | Foundation parent for #40. |
| #40 | WS-02 landing shell | `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d` | `feat/landing-phase1-design-system` / `26a40226e9f77d83af520871d406b8fc769069b0` | Ahead 9; merge base equals #38 head. | Preserve stack on #38; owns route/bootstrap surface. |
| #42 | WS-02 hero companion | `93134a01555e946bfc4452f6fb58b264eb573670` | `feat/landing-phase2-architecture` / `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d` | Ahead 18; merge base equals #40 head. | Preserve stack on #40; consumes WS-01 renderer. |
| #44 | WS-03 intelligence | `27f0eb56b6f277022380f225714666e377a1890a` | `docs/landing-phase2-contracts` / `3632a55ceac6a88bedc436af09754bc01b23c719` | Ahead 45; merge base equals Phase 2 head. | Independent contract-based stack; preserve Chat 00 router ownership and fail-closed capability seam. |
| #47 | WS-04 voice runtime | `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34` | `main` / `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` | Ahead 28; merge base equals main base. | Independent Chat 04-owned speech slice; exact-head CI still required. |
| #49 | WS-01 Phase 2 model | `82e3823652f128b1d31d86447b3d50f45009ce24` | `feat/ws01-phase1-3d-technology-architecture` / `43389d7712d6e6d07060bd12caad2aef5f003251` | Ahead 12; merge base equals #37 head. | Strictly stacked on #37; do not integrate independently. |
| #50 | WS-06 Phase 0 audit | `3b23438b09097c73339d324e644db94d2661dd23` | `main` / `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` | Ahead 5; merge base equals main base. | Documentation/audit only. |
| #52 | WS-06 Phase 1 architecture | `993ae5cb1492b42a36daf221824c590dc6170297` | `docs/chat06-phase0-identity-audit` / `3b23438b09097c73339d324e644db94d2661dd23` | Ahead 4; merge base equals #50 head. | Strictly stacked on #50; no guest runtime implementation implied. |
| #51 | WS-07 QA architecture | `f64807288fa0da6ae661a1ffb467aa0d1c7cf40b` | `docs/landing-phase4-workstream-plans` / `ec79aa2f3a260817c9653ef778bb59c36e04f442` | Compare reported diverged; base ref is five commits behind current Phase 4 branch at audit. PR metadata reports mergeable=false. | Reconcile branch base with latest Phase 4 docs before integration; do not retarget automatically. |
| #48 | WS-02 Phase 4 acknowledgement | `6b5c703eb0fd0574cb44b4e08391136e1585cd28` | `docs/landing-phase4-workstream-plans` / `ec79aa2f3a260817c9653ef778bb59c36e04f442` | Base ref is five commits behind current Phase 4 branch at audit. PR metadata reports mergeable=false. | Governance acknowledgement only; reconcile branch base later, not a runtime dependency. |

### Topology findings

- WS-02 stack is linear: **#38 → #40 → #42**. Preserve this order.
- WS-01 stack is linear: **#37 → #49**. Preserve this order.
- WS-06 stack is linear: **#50 → #52**. Preserve this order.
- #44 and #47 are separate producer slices based on their respective Phase 2/main baselines.
- #48 and #51 reference the earlier Phase 4 head `ec79aa2...`; current Phase 4 branch advanced after that commit. Both currently report `mergeable=false`; do not merge or silently rebase them.
- #37 branch-ref compare reports divergence against current Phase 2 branch ref despite PR metadata naming the Phase 2 base SHA. Re-fetch exact refs and inspect commit graph before any merge-base or rebase operation.
- No branch was retargeted, rebased, merged or closed as part of this audit.

## 5. Changed-file overlap and ownership constraints

- **WS-01 #37:** `.github/workflows/daily-os-ci.yml`, `frontend/src/components/Companion3D.tsx`, Blender tooling, GLB tests and Playwright config. Shared renderer and CI changes require Chat 00 coordination.
- **WS-01 #49:** Blender generator/profile/manifest/test files and CI workflow. It is stacked on #37; keep the rig, animation, viseme and export contract stable.
- **WS-02 #38/#40/#42:** stylesheet overlap across design system, route shell and hero. #40 and #42 are stacked; do not cherry-pick conflicting CSS or bootstrap changes without dependency review.
- **WS-03 #44:** only Landing intelligence/orchestration modules, tests and implementation docs in its declared change list. Chat 00 retains central `backend/app/main.py` router registration.
- **WS-04 #47:** isolated Chat 04 speech locale/recognition adapter, focused browser tests and existing voice regression test. No ownership transfer to UI/renderer workstreams.
- **WS-06 #50/#52:** identity audit/architecture documentation only; no runtime guest session implementation evidenced.
- **WS-07 #51:** `tests/landing/**` architecture and fixture manifest only; no claim of end-to-end runtime tests.
- **WS-02 #48:** Phase 4 acknowledgement documentation only.

## 6. Critical implementation blockers (tracked, not falsely marked complete)

### WS-03
- Database-atomic idempotency for simultaneous duplicate submissions remains outstanding.
- In-process worker lacks durable queue/crash recovery.
- Conversation/history pagination and durable audit projection remain incomplete.
- Full normative schema conformance, lifecycle/cancellation/race tests and adversarial prompt-injection tests remain required.
- Landing router is not yet registered in `backend/app/main.py`; Chat 00 owns the single registration change.
- Capability execution remains disabled/fail-closed until canonical registry ownership, typed invocation seam, actor policy and approval behavior are verified.

### WS-04
- PR #47 fetched current head: `2cf126cdf6919ec2ccffdac0c2ed9c5b71410f34`.
- Exact-head CI, UI wiring, transcript confirmation and browser/device microphone/language acceptance must be demonstrated.

### WS-01
- Resolve five software findings recorded on #37: interrupt/task-state projection separation; trusted audio URL origin; deterministic GLTF replacement/disposal and callback ordering; playback rejection fallback/degraded signal; strict envelope timestamp/order validation.
- Physical-device performance and visual identity acceptance remain final gates.

### WS-06
- Guest identity/session issuance, expiry, revocation, quotas and actor resolver are not yet evidenced as implemented.
- Guest A0 is informational-only; no private retrieval, principal resources or mutations.
- Public onboarding must not expose administrative master credentials.

### WS-07
- Schema fixture pinning and conformance architecture exist, but integrated runtime E2E evidence is still pending.
- No test pass is claimed until executed against an exact integrated SHA.

## 7. Execution order

| Order | Slice | Lead | Exit evidence |
|---|---|---|---|
| 5.1 | Preserve/verify existing stacks and reconcile stale/diverged bases | Chat 00 + WS-01/02/06/07 | Fresh exact-head/base/merge-base audit immediately before branch operations; no unreviewed conflicts |
| 5.2 | Implement WS-06 actor resolver and guest-session foundation | Chat 06 | Trusted server actor context, guest A0 deny matrix, principal compatibility tests |
| 5.3 | Harden WS-03 task persistence/lifecycle and router integration | Chat 03 + Chat 00 | Atomic idempotency, durable execution/recovery, schema/ownership tests, route registration tests |
| 5.4 | Complete WS-04 voice adapter/UI handshake | Chat 04 + Chat 02 | Confirmed transcript submission, interruption/fallback tests, exact-head CI |
| 5.5 | Implement WS-05 capability-card projection | Chat 05 + Chat 03 | Schema-driven cards from trusted server metadata; no client authority |
| 5.6 | Integrate public UI with producer interfaces | Chat 02 | Responsive accessible UI with server-authoritative states |
| 5.7 | Run WS-07 cross-workstream conformance and E2E | Chat 07 | Exact integrated SHA, negative/security matrix and reproducible report |

Independent work may proceed within owned paths. Shared integration follows the dependency edges. Do not activate guest access, capability execution or cross-actor operations until their server-side controls exist and pass tests.

## 8. Phase 5 acceptance

- [x] Workstream dependency graph and producer/consumer edges recorded.
- [x] Current PR heads, base refs/base SHAs and changed-file scopes fetched from GitHub.
- [x] Merge-base/ahead/behind observations recorded for active implementation stacks.
- [x] WS-01, WS-02 and WS-06 linear stacks identified.
- [x] Stale Phase 4 bases on #48/#51 and divergence on #37 explicitly recorded as integration blockers.
- [x] Shared-file overlap and protected ownership risks recorded.
- [x] Critical runtime blockers and fail-closed constraints recorded.
- [x] Sequential implementation order and evidence-based exit gates defined.
- [x] No PR retarget, rebase, merge or close performed.
- [x] Owner approvals and independent reviews deferred to final approval pass.

**Formal decision: Phase 5 is ACCEPTED as dependency and critical-path management. This acceptance records the actual topology, including unresolved branch risks; it does not claim those risks have been repaired, accept runtime implementations, activate capabilities or authorize merges. Phase 6 may begin.**
