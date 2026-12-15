# Companion OS Living Intelligence Landing — Project Status

**Master control:** Chat 00  
**Shared contract baseline:** v1.0.0  
**Execution policy:** Implement phases sequentially. Owner approvals, independent reviews and merge authorization are deferred to the final approval pass. Keep all phase/workstream PRs unmerged until final integration and release authorization.

## Master phase status

| Phase | Scope | Status | Branch / PR | Notes |
|---|---|---|---|---|
| 0 | Existing project audit | ACCEPTED | `docs/landing-phase0-audit` / #34 | Audit only; no runtime changes. |
| 1 | Master technical architecture | ACCEPTED | `docs/landing-phase1-architecture` / #36 | Logical architecture and reuse boundaries accepted. |
| 2 | Shared technical contracts | ACCEPTED | `docs/landing-phase2-contracts` / #39 | v1.0.0 baseline frozen; downstream workstreams conform. |
| 3 | Repository/Git governance | ACCEPTED | `docs/landing-phase3-git-governance` / #43 | Governance controls documented; no merge authorization implied. |
| 4 | Workstream assignment and execution plans | ACCEPTED | `docs/landing-phase4-workstream-plans` / #46 | Seven charters, ownership boundaries, PR/branch mapping and integration decisions recorded. Owner approvals/reviews deferred to final pass. |
| 5 | Dependency/critical-path management | ACCEPTED | `docs/landing-phase4-workstream-plans` / #46 | Exact current PR heads/bases, ancestry, changed-file overlaps, stale/diverged branches, blockers and implementation order recorded in `PHASE_5_DEPENDENCY_AND_CRITICAL_PATH_PLAN.md`. |
| 6 | Integration governance | BLOCKED | `docs/landing-phase6-integration-governance` / #56 | Producer failure diagnosed and assigned; WS-01/03/04/05/06/07 runtime gates and exact-SHA integrated candidate remain open. |
| 7 | Security and AI governance | IN PROGRESS | `docs/landing-phase7-security-ai-governance` / #71; implementation #88; concurrency fix #89 | Threat model, security controls, regression tooling and secret scanning implemented in Chat 00; guest, raw SQL/Core, prompt/retrieval and producer-owned evidence remain open. Phase 6 remains BLOCKED. |
| 8 | QA and acceptance | IN PROGRESS | `feat/chat00-phases7-10-implementation` / #88 | 12-journey model, exact-SHA evidence rules, manifest validator, regression tests and dedicated CI implemented. Producer-integrated E2E, device, performance and final evidence remain blocked/open. |
| 9 | Release/deployment governance | IN PROGRESS | `feat/chat00-phases7-10-implementation` / #88 | Exact-SHA and production configuration preflight implemented; protected deployment, restore/rollback and production smoke evidence remain open. |
| 10 | Documentation/project memory | IN PROGRESS | `feat/chat00-phases7-10-implementation` / #88 | Documentation index, status policy, ADR/workstream templates and integrity gate implemented; live workstream backfill and historical reconciliation remain open. |

## Workstream register

> Historical snapshot from the 2026-12-15 Phase 7 audit. These producer heads/statuses are not a live refresh; Phase 10 backfill remains open. Do not use this table as current exact-head CI evidence.

| ID | Owner chat | Scope | Repository activity | Implementation status |
|---|---|---|---|---|
| WS-01 | Chat 01 | 3D Companion | PRs #37, #49 | BLOCKED — #37 head `43389d7712d6e6d07060bd12caad2aef5f003251`, run `49485172881` fails generated-GLB viewer acceptance on provenance expectation; renderer's trust downgrade must not be weakened. |
| WS-02 | Chat 02 | Landing UI | PRs #38, #40, #42, #48 | IN PROGRESS — design system, route/shell and hero slices; stacked integration/ancestry reconciliation remains. |
| WS-03 | Chat 03 | AI Intelligence | PRs #41, #44 | BLOCKED — #44 head `cb21ef33621bc1582b9552c8c943ce0e4e11c0c7`, run `49498923264` fails backend tests; frontend passes. Landing security remediation/evidence requested in comment `7728861380`. |
| WS-04 | Chat 04 | Voice | PR #47 | IN PROGRESS — head `4b06e8282a889cc51aa3b706748ea1934b28b361`, run `49492868350` backend/frontend CI passed; transcript handshake and physical-device acceptance pending. Phase 7 provenance evidence requested in comment `7728863170`. |
| WS-05 | Chat 05 | Dynamic Capability Cards | PR #54 | IN PROGRESS — capability discovery implementation exists; exact-head CI still running at last check. |
| WS-06 | Chat 06 | Guest/Auth | PRs #50, #52, #55 | IN PROGRESS — #55 head `6ad079a1335086b55ecc5b54057dc04a616e792b`, run `49494059299` backend/frontend CI passed; guest A0 deny, concurrent quota and trusted actor resolver evidence remain pending (request `7728862382`). |
| WS-07 | Chat 07 | Integration/QA | PRs #51, #57 | IN PROGRESS — #57 head `43e2e7a6fed8db13029980acd193bdec280a6638` has no exact-head PR workflow run; request `7728864009` asks for CI and integrated security suite. |

Workstream activity is not implementation acceptance. CI success is not security certification, device acceptance, deployment success or merge authorization.

## Phase 5 topology findings

- WS-02 stack: #38 → #40 → #42.
- WS-01 stack: #37 → #49.
- WS-06 stack: #50 → #52.
- #48 and #51 reference an older Phase 4 base and currently report mergeable=false.
- #37 branch-ref comparison reports divergence against the current Phase 2 branch ref; exact ancestry must be rechecked before integration.
- No branch was retargeted, rebased, merged or closed during Phase 5.
- WS-03 database-atomic idempotency/durable worker and WS-06 guest resolver remain runtime blockers.
- WS-04 exact-head CI and device/browser evidence remain pending.
- WS-01 software findings and WS-07 integrated E2E remain pending.

Detailed head/base SHAs, merge-base observations, changed-file ownership and sequencing are recorded in `PHASE_5_DEPENDENCY_AND_CRITICAL_PATH_PLAN.md`.

## Approval sequencing

Owner approvals, independent reviews and merge authorization are intentionally deferred until implementation, integration, security, QA and release evidence are complete. This does not waive technical safeguards: protected-file ownership, server-side authorization, frozen contract conformance and fail-closed behavior remain mandatory during implementation.

## Chat 00 implementation checkpoint — Phases 7–10

**Implementation branch:** `feat/chat00-phases7-10-implementation`  
**Approval policy:** All owner approvals, independent sign-offs and merges remain deferred to the collective final pass.

| Phase | Implementation status | Delivered in this branch | Still outstanding |
|---|---|---|---|
| 7 — Security and AI governance | IN PROGRESS | Secret scanning utility, regression tests, security findings register and governance CI gate. | Full route authorization and raw SQL/Core inventory; guest A0 and WS-03 prompt/retrieval controls; PostgreSQL concurrency evidence; producer-owned voice/capability safeguards; integrated WS-07 security run. |
| 8 — QA and acceptance | IN PROGRESS | QA strategy; 12 acceptance journeys; exact-SHA evidence rules; structural manifest validator; manifest regression tests; docs-gate phase-row fix; read-only governance CI. | Current WS-07 integrated candidate and exact-head full E2E/security conformance; route-level guest/principal negative coverage; physical device/voice/3D and manual accessibility evidence; agreed performance thresholds and measurements; populated real evidence manifest; production smoke. |
| 9 — Release and deployment | IN PROGRESS | Exact-SHA release preflight, production configuration validator and regression tests; deployment secrets excluded from PR CI. | Protected deployment environment, real provider configuration, artifact digest, backup/restore, rollback and production smoke evidence. |
| 10 — Documentation and project memory | IN PROGRESS | Documentation source-of-truth policy, workstream record schema, documentation integrity gate, release evidence template and security register. | Backfill current WS-01–WS-07 exact heads; ADR linking and final historical reconciliation. |

### QA automation controls

- `scripts/landing_secret_scan.py`
- `scripts/landing_release_gate.py`
- `scripts/landing_docs_gate.py`
- `scripts/landing_acceptance_gate.py`
- `backend/tests/test_landing_governance_tooling.py`
- `backend/tests/test_landing_acceptance_gate.py`
- `.github/workflows/landing-governance-gates.yml`

### Exact-head CI checkpoint — 2026-12-15

- Chat 00 branch head under verification: `19db912e7a39de2b3f75f394441e3e25264b0feb`.
- Landing governance run `49577922124`: SUCCESS. Governance regression tests, secret scan, release SHA check, docs completeness and frontend source/generated-bundle secret scan passed.
- Daily OS backend CI run `49577922235`: IN PROGRESS at last inspection. Browser acceptance/accessibility and backend test/migration stages were still running; no overall pass is claimed.
- WS-07 Wave A PR #78 head `a6d47132666de964d1e3e6293aa479624b9fdac2`: no exact-head workflow run found.
- WS-07 frontend-only PR #79 head `123d0d03792e86dc6eeb37767f56e390d3fa6deb`, run `49502041367`: SUCCESS; frontend-only conformance is not integrated application E2E.
- Producer evidence remains non-uniform: prior WS-01 exact-head CI failed; WS-03 exact-head run was cancelled; WS-04 and WS-06 recorded CI successes do not supply the missing integrated/device acceptance evidence.

These additions are implementation deliverables, not proof that producer security requirements, integrated acceptance or production readiness are complete. Phase 8 remains IN PROGRESS until the explicit remaining items are evidenced. No deployment, merge, owner approval or formal acceptance was performed.
