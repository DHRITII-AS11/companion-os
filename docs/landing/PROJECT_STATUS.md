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
| 9 | Release/deployment governance | IN PROGRESS | `feat/chat00-phases7-10-implementation` / #88 | Added exact-SHA + production config preflight, candidate-bound SHA-256 release-evidence manifest validator, negative-path CI and tests. Real artifact, protected deployment, restore/rollback, monitoring and production smoke evidence remain absent. |
| 10 | Documentation/project memory | IN PROGRESS | `feat/chat00-phases7-10-implementation` / #88 | Added append-only ADR-001, WS-01–WS-07 backfill register, expanded docs integrity gate and CI. Producer-owned live exact-head backfill and historical reconciliation remain open. |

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


## Archived Phase 6/7 execution history (retained from prior status snapshots)

## Phase 6 latest execution note — 2026-12-15
- #37 exact-head run 49485172881: GLB and backend jobs passed; frontend Playwright suite failed across five browser projects because the test expected client-supplied legacy provenance to be promoted to `forced_alignment`; renderer returned the safe `estimated_grapheme` classification. Finding assigned to WS-01 in PR comment 7727606085.
- #44 current head `71e5722830e34315c8761acfb9510a015fd8f433`: mergeable=false; no exact-head pull_request workflow run returned. Coordination comment 7727606866.
- #47 current head `3466afc44d3b16e2e8602f4ca6f87ed2ca5aef3f`: run 49490765731 was in progress at inspection. Coordination comment 7727607929.
- #49 current head `f36491d503d386037a6e8277ee67593decdfd111`: run 49490720844 queued; GLB job passed, remaining jobs pending.
- #56 governance branch run 49490480145 succeeded; this does not establish runtime integration.
- Phase 6 remains BLOCKED. No producer-owned files were modified, no PRs merged/retargeted, and approvals remain deferred.
## Phase 6 latest integration checkpoint — 2026-12-15
- Chat 00 draft PR #61: `feat/chat00-phase6-ws03-composition-integration-v2`, commit `4b757d06061aed68bbc1f5774cc6392a102da14c`. Registers the WS-03 router and schedules informational task recovery from application lifespan. Guest routes remain principal-only/fail-closed; capability execution remains disabled. Exact-head CI run 49491791806 was queued at inspection.
- WS-03 PR #44 exact head `40f3d75168b138ea20020382e552c5000d2bbf27`: mergeable; run 49491676366 in progress at inspection.
- WS-04 PR #47 exact-head run 49490765731: SUCCESS; UI/device acceptance remains open.
- WS-05 PR #54 exact head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`: run 49491109808 in progress; frontend passed, backend still running.
- WS-06 PR #55 exact-head run 49490258003: FAILURE in guest quota exhaustion test; 335 passed, 4 skipped, 1 failed. Fix assigned in PR comment 7727684957.
- WS-07 PR #57 exact head `43e2e7a6fed8db13029980acd193bdec280a6638`: no exact-head PR workflow run returned; CI requested in comment 7727685606.
- WS-01 PR #37 remains blocked by failing provenance assertion; PR #49 workflow still running at last check.
- Phase 6 remains BLOCKED; no PR merged and approvals remain deferred.
## Phase 6 exact-head refresh — 2026-12-15 (latest)
- #37 head `43389d7712d6e6d07060bd12caad2aef5f003251`, run 49485172881: FAILURE; GLB/backend pass, generated-GLB viewer test fails on all five projects because its expectation conflicts with the renderer's safe untrusted-provenance downgrade. WS-01 notified in #37 comment 7727840336.
- #44 head `40f3d75168b138ea20020382e552c5000d2bbf27`, run 49491676366: SUCCESS.
- #47 current head `6bead2fa85c889d5c0a1ab532fdaf4e8cc449967`, run 49490765731: SUCCESS; transcript/UI handshake and physical-device evidence remain open.
- #49 head `f36491d503d386037a6e8277ee67593decdfd111`, run 49490720844: SUCCESS; stacked renderer dependency and acceptance evidence remain open.
- #54 head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`, run 49491109808: SUCCESS; isolated CI only, integrated policy projection not yet accepted.
- #55 head `fba080eb21318a6b51552baf8bf17bc82b28ca3c`, run 49490258003: FAILURE; quota over-consumption assertion still fails (335 passed, 4 skipped, 1 failed). WS-06 notified in #55 comment 7727840998.
- #57 head `43e2e7a6fed8db13029980acd193bdec280a6638`: no exact-head pull_request workflow. WS-07 notified in #57 comment 7727842472.
- #61 head `4b757d06061aed68bbc1f5774cc6392a102da14c`, run 49491791806: FAILURE; frontend passes, backend fails because WS-03 test still expects router registration to be absent (404), but Chat 00 composition now correctly registers it (200). WS-03 notified in #44 comment 7727841803.
- #56 head `65dd2dfcd04838a8946f7938e374e4c1fe1484bc`, run 49491897744: CANCELLED.
All tracked PRs #37/#44/#47/#49/#54/#55/#57/#61/#56 remain open and unmerged; mergeable=true at refresh. Phase 6 remains **BLOCKED**: no integrated candidate manifest or exact-SHA independent conformance/E2E evidence exists. Owner approvals and merge authorization remain deferred. Do not advance to Phase 7.
## Phase 6 implementation refresh — 2026-12-15
The live refresh supersedes older snapshots above where the same PR is listed:
- #37 head `43389d7712d6e6d07060bd12caad2aef5f003251`, run 49485172881: FAILURE; provenance assertion still conflicts with safe downgrade of untrusted client provenance.
- #44 head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`, run 49493180109: PENDING; this is newer than the previously recorded green #44 head.
- #47 head `4b06e8282a889cc51aa3b706748ea1934b28b361`, run 49492868350: IN PROGRESS; transcript/UI and device evidence remain open.
- #49 head `f36491d503d386037a6e8277ee67593decdfd111`, run 49490720844: SUCCESS; still stacked on #37.
- #54 head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`, run 49491109808: SUCCESS; isolated CI only.
- #55 head `fba080eb21318a6b51552baf8bf17bc82b28ca3c`, run 49490258003: FAILURE; quota over-consumption remains unresolved.
- #57 head `43e2e7a6fed8db13029980acd193bdec280a6638`: no exact-head PR workflow returned.
- #61 head `4b757d06061aed68bbc1f5774cc6392a102da14c`, run 49491791806: FAILURE; backend has the stale pre-composition 404 assertion. #61 remains based on older #44 head and must be ancestry-audited before reconciliation.
- #56 governance head `77527df7f473e2b5499a2460f665233a586d58c8`, run 49492669960: SUCCESS (docs only).
Chat 00's composition-root implementation remains in draft PR #61: router registration and informational-task startup recovery, with guest access fail-closed and capability invocation disabled. No cross-workstream source files were changed. Phase 6 remains BLOCKED pending producer fixes, safe ancestry reconciliation, and exact-SHA integrated conformance/E2E evidence. No merges or approvals were performed.
## Phase 6 composition candidate v3 — 2026-12-15
- Created draft PR #69 from the exact current WS-03 producer head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`; only Chat 00-owned `backend/app/main.py` changed (16 additions). The producer delta from the previous base is six commits and does not touch that file.
- PR #69 head: `c61e87b832c79e5fd54131fb871b58bba4a3557e`; exact-head `pull_request` workflow has not yet appeared. PR #61 was closed unmerged as superseded.
- The router-registration stale 404 test remains in WS-03-owned tests. WS-03 must correct it without weakening principal/auth checks. Guest access remains fail-closed; capability invocation remains disabled.
- Phase 6 remains **BLOCKED** pending exact-head CI, producer fixes, trusted WS-06 actor/quota integration, WS-07 conformance/E2E against the integrated candidate, and a complete candidate manifest. No PRs were merged and approvals remain deferred.
## Phase 6 live execution refresh — 2026-12-15
Fresh exact-head GitHub evidence supersedes older status notes above:
- #37 / WS-01 head `43389d7712d6e6d07060bd12caad2aef5f003251`, run 49485172881: FAILURE. GLB/backend pass; generated-GLB frontend acceptance fails on the untrusted cue-provenance assertion. WS-01 owns the fix.
- #44 / WS-03 head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`, run 49493180109: FAILURE. Frontend passes; backend test step fails. The known stale test still expects the route to be unregistered (404) after Chat 00's approved composition registration. WS-03 owns updating the assertion while retaining auth checks.
- #47 / WS-04 head `4b06e8282a889cc51aa3b706748ea1934b28b361`, run 49492868350: SUCCESS. Transcript/UI handshake and physical-device evidence remain outstanding.
- #49 / WS-01 model head `f36491d503d386037a6e8277ee67593decdfd111`, run 49490720844: SUCCESS, but remains stacked on failing #37.
- #54 / WS-05 head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`, run 49491109808: SUCCESS; integrated policy/metadata projection is still unverified.
- #55 / WS-06 guest runtime head advanced to `6ad079a1335086b55ecc5b54057dc04a616e792b`; exact-head run 49494059299: SUCCESS. The previous quota failure is cleared on this newer head. Trusted actor resolver integration with WS-03 and guest-denial evidence remain open.
- #57 / WS-07 head `43e2e7a6fed8db13029980acd193bdec280a6638`: no exact-head pull_request workflow run returned.
- #69 / Chat 00 composition head `c61e87b832c79e5fd54131fb871b58bba4a3557e`, run 49494324988: FAILURE. Frontend passes; backend test step fails on the same known WS-03 stale 404 expectation. Chat 00's only source change remains `backend/app/main.py`.
- #56 / Chat 00 governance head `b9e222ba4895e63ff2f4ec5fe3130a93e9e20048`, run 49494394805: in progress at refresh; governance CI does not establish runtime acceptance.
Active composition PR: #69 (draft/open/unmerged). Superseded #61 is closed unmerged. Guest access remains fail-closed; capability invocation remains disabled. No producer-owned files were modified; no PRs merged, rebased or retargeted.
**Phase 6 remains BLOCKED.** There is no exact integrated candidate manifest or independent WS-07 conformance/security/E2E pass. Phase 7 remains NOT STARTED. Owner approvals and merge authorization remain deferred to the final pass.
## Phase 6 and Phase 7 live completion checkpoint — 2026-12-15
### Phase 6 — BLOCKED
- Added `docs/landing/PHASE_6_LIVE_COMPLETION_BLOCKER_LEDGER.md` on the Phase 6 governance branch. It records refreshed PR heads, exact-head CI evidence, ownership boundaries and remaining exit gates.
- Current WS-03 PR #44 head is `718a5d3f0306bb7ffe4ba0f67b260b545d262924`; exact-head run `49496258254` was IN PROGRESS at checkpoint. No pass/fail conclusion is claimed.
- Chat 00 composition PR #69 remains at `c61e87b832c79e5fd54131fb871b58bba4a3557e`; run `49494324988` failed in backend tests while frontend passed. It must be rebuilt after WS-03 fixes its owned stale route assertion and ancestry is rechecked.
- WS-01 #37 remains failed on provenance-test expectation; WS-07 #57 still has no exact-head workflow run. WS-04 device/UI evidence, WS-05 integrated projection and WS-06 trusted actor consumer integration remain open.
- Phase 6 governance ledger commit `e403a4dd36fffdf477a19c3a110bfc9891abc7db`; exact-head PR workflow run `49496555099` was QUEUED at checkpoint.
### Phase 7 — IN PROGRESS / NOT ACCEPTED
- Added `docs/landing/PHASE_7_LIVE_SECURITY_AUDIT.md` on the Phase 7 branch, recording verified source observations, open findings and evidence gaps.
- Inspected principal token verification/production configuration in `backend/app/security.py`, tenant-aware ORM filters and owner assignment in `backend/app/db.py`, and Chat 00 composition in `backend/app/main.py`.
- Open finding SEC-FIND-001: process-local `SlidingWindowRateLimiter` is not a distributed enforcement primitive. Production callsite impact remains unverified; WS-06/platform owners must prove atomic shared-store use across production-facing admission paths and multi-process concurrency.
- Open finding SEC-FIND-002: #69 integrated backend CI failure blocks security validation on a composed candidate.
- Open finding SEC-FIND-003: no exact-head WS-07 workflow or independent integrated-candidate security/conformance/E2E evidence.
- Capability execution remains disabled; guest access remains fail-closed pending trusted actor integration.
- Phase 7 audit commit: `e692ee330fad99aeddc7309b6d6bd4d2c8d559e3`. No exact-head pull_request run was returned at checkpoint.
Owner coordination comments were posted to #37, #44 and #57 (IDs `7728402607`, `7728403393`, `7728404163`). These request fixes/evidence only. No owner approvals, formal reviews or merges were performed.
## Phase 6/7 remediation execution — 2026-12-15
### Phase 6 composition candidate v4
- Freshly compared superseded Chat 00 PR #69 (`c61e87b832c79e5fd54131fb871b58bba4a3557e`) against current WS-03 head `4a41b9cb5f54316c7ee21cd0b3ad015d2e867f3b`. GitHub reports divergence with merge base `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`; WS-03 has five commits after the merge base, and its changed-file list does not include `backend/app/main.py`.
- Reconstructed the Chat 00 composition change on a fresh branch from the exact current WS-03 head, preserving its current `main.py` and adding only router registration plus startup informational-task recovery.
- New draft PR #75: `feat/chat00-phase6-ws03-composition-integration-v4` → WS-03 branch; head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`; exactly one changed file, `backend/app/main.py` (16 additions, 0 deletions). Guest access remains principal-only/fail-closed; capability execution remains disabled.
- Exact-head PR workflow run `49497126997` was IN PROGRESS at checkpoint. No CI pass claimed.
- PR #44 current head `4a41b9cb5f54316c7ee21cd0b3ad015d2e867f3b`; exact-head run `49496537564` completed FAILURE (frontend success; backend tests failed). The obsolete WS-03 test `test_landing_router_is_not_registered_until_central_composition_approval` still asserts 404 for the route now intentionally registered. WS-03 was asked to replace it with positive registration plus missing/invalid-credential denial tests, preserving principal guard checks (comment `7728517652`).
- WS-01 was asked to correct the client-supplied cue provenance expectation without weakening provenance trust (comment `7728516777`).
- WS-07 was asked to trigger exact-head CI and independently verify candidate #75 (comment `7728518469`).
### Phase 7 security audit refinement
- Inspected production middleware and shared limiter implementation. Production explicitly uses database-backed `consume_shared_rate_limit`; process-local `SlidingWindowRateLimiter` is used only in development/test. Shared limiter exceptions fail closed with 503; its fixed-window counter uses atomic SQL increment and handles first-insert races. SEC-FIND-001 is therefore downgraded from a potential production bypass to a Low assurance gap pending concurrent PostgreSQL tests and guest-path verification.
- Added Landing router source observations: principal dependency on session/conversation/task/SSE endpoints, rejection of implicit legacy-local actor, owner predicates, owner-bound conditional task transitions, preauthorized event stream and DB shared quota call. WS-03 tests exist for cross-principal denial and retrieval ownership/citation allow-list, but its latest exact-head backend CI failed, so these are not treated as passing evidence.
- Updated `docs/landing/PHASE_7_LIVE_SECURITY_AUDIT.md`; audit refinement commit `3a90c01069d97f5c0f6a3838f8915553eedf9cdf`.
- Phase 7 still requires exhaustive route/raw SQL/background-worker inventory, secret-canary and concurrent quota evidence, and independent WS-07 verification.
### Current disposition
- Phase 6: **BLOCKED** — WS-01 failing test, WS-03 backend CI failure/owner correction, WS-06 guest resolver consumer evidence, WS-04 device/UI evidence, WS-05 integrated policy projection and WS-07 integrated conformance are unresolved.
- Phase 7: **IN PROGRESS / NOT ACCEPTED** — existing controls are documented and one false-positive concern was narrowed, but full coverage and independent tests are not complete.
- Phase 6 governance PR #56 exact-head run `49496555099`: SUCCESS (docs/governance CI only).
- No PR merged, no owner approval requested, no deployment or release acceptance claimed.
### Phase 7 implementation pass — 2026-12-15
- Added `docs/landing/PHASE_7_ROUTE_AND_PERSISTENCE_INVENTORY.md` (commit `c85f3d1278d0cda4281fbb74fd8d2a197f5ba429`): source-declared route inventory for the inspected composition root and Landing router, plus observed scheduler/startup/SSE/task-worker/ORM/Core callsites. Scope is explicitly partial; it is not the full mounted-app route matrix or repository-wide SQL inventory.
- Updated the live audit to correct workflow `49499827885`: latest previously recorded Phase 7 governance head completed **CANCELLED**, not SUCCESS.
- PR #77 exact-head test workflow `49499029268` is **SUCCESS** on `e2aa4d3c14810ca5deab5cfee9a598728c5e93c4`.
- Latest governance documentation changes are committed on `docs/landing-phase7-security-ai-governance`; exact-head CI must be refreshed after these commits.
- Phase 7 remains **IN PROGRESS / NOT ACCEPTED**. Outstanding producer-owned evidence: WS-03 current green CI and prompt/retrieval/capability denial tests; WS-04 transcript/provenance/device evidence; WS-05 trusted projection evidence; WS-06 guest A0/token/quota evidence; WS-07 independent integrated security/conformance/E2E. Chat 00 still needs full route/SQL inventory, PostgreSQL multi-connection quota tests and secret-canary scanning.
- Phase 6 remains **BLOCKED**. No approval, merge, security certification or release disposition is claimed.
### Phase 7 follow-through — latest refresh
- Phase 7 governance PR #71 exact-head run `49500791380` passed on head `b105215833e306d633b7257c9d91064456cb1345`. New audit/plan commits follow that head and need their own exact-head CI refresh.
- Chat 00 updated `.github/workflows/daily-os-ci.yml` on PR #75 (workflow commit `ac14d149f5cea2dd7a652064968c3f8e610de87d`) to include root `tests/landing/**` path filters and a conditional WS-07 composition integration job.
- WS-03 PR #44 advanced to `c1ba46aaeb70ca16ea0a5439385f65accb54ac33`; exact-head run `49501619410` failed (16 failed / 419 passed / 4 skipped; frontend passed). Log evidence includes Landing presentation test signature mismatch and task recovery count mismatch. Owner remediation comment `7729292325`.
- WS-07 PR #78 Wave A composition E2E head `a6d47132666de964d1e3e6293aa479624b9fdac2` has no exact-head run. It still targets old PR #75 base `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`; owner asked to sync to the new shared CI base (comment `7729293278`).
- WS-07 PR #79 Wave C frontend browser conformance head `123d0d03792e86dc6eeb37767f56e390d3fa6deb`, run `49502041367` was IN PROGRESS at last refresh; frontend-only result does not establish integrated E2E.
- Phase 6 remains BLOCKED. Phase 7 remains IN PROGRESS / NOT ACCEPTED. No approval, merge, deployment, or release action was taken.
### Phase 7 shared quota hardening — 2026-12-15
- Chat 00 PR #77 now changes the shared database limiter to use atomic `UPDATE ... RETURNING request_count`, avoiding a racy follow-up read that could over-deny requests under concurrency.
- Added a PostgreSQL-only 80-concurrent-call regression with a limit of 13, checking both exact successful consumes and persisted bucket count.
- Added a dedicated CI step to migrate the PostgreSQL service DB and execute the regression.
- PR #77 current head: `ee7eb9cf78a18f01dfbf6ac028c15794423d24b8`; exact-head workflow `49502942253` queued/in progress at checkpoint. Finding SEC-FIND-001 remains open until this passes; WS-06 guest quota remains a separate owner dependency.
- Phase 7 remains IN PROGRESS / NOT ACCEPTED.
### Latest verification refresh
- WS-07 PR #79 exact-head run `49502041367` passed backend and frontend jobs for its frontend-only browser conformance contribution. This is not combined application E2E.
- Chat 00 PR #77 current head `ee7eb9cf78a18f01dfbf6ac028c15794423d24b8`, run `49502942253`: in progress, including new PostgreSQL quota concurrency test.
- Phase 7 PR #71 current head `b4a23893b27dd6a56539455608729a989c52b126`, run `49503077516`: in progress after latest audit updates.
- WS-07 PR #78 Wave A still has no exact-head run; it must synchronize to workflow-enabled Chat 00 PR #75 base.
- Phase 7 remains IN PROGRESS / NOT ACCEPTED. Phase 6 remains BLOCKED.


## Phase 9–10 implementation refresh — 2026-12-15

**Implementation branch:** `feat/chat00-phases7-10-implementation`  
**Latest recorded head:** `0e7875f151cc23f4e29881c3d04e4ab853c461ed`  
**Disposition:** Implementation additions committed to draft PR #88; no approvals, merge or deployment performed.

### Phase 9 additions
- Added `scripts/landing_release_evidence_gate.py` for fail-closed validation of candidate SHA, SHA-256 artifact digest, four successful exact-SHA workflow runs and six operational evidence gates.
- Added `backend/tests/test_landing_release_evidence_gate.py` covering valid structure, mismatched SHA, missing restore/rollback evidence, malformed digest, failed run and explicit approval/deployment state.
- Added a blocked starter manifest; governance CI verifies it is rejected.
- Protected deployment, real artifact provenance, backup/restore, rollback, monitoring and production smoke remain external/authorization-dependent.

### Phase 10 additions
- Added `workstreams/README.md` with explicit WS-01–WS-07 REFRESH REQUIRED dispositions and a repeatable PR/head/workflow/job backfill protocol. This avoids inventing current owner status from stale snapshots.
- Added proposed append-only `decisions/ADR-001-trust-boundaries-and-release-evidence.md`.
- Expanded documentation integrity validation to require the new register, manifest and ADR and all seven workstream identifiers.
- Added all new governance tests to the dedicated CI workflow.

### Verification boundary
These additions are implementation only until the workflow runs on this exact head and all jobs pass. The example release manifest is intentionally invalid. Phase 9 and Phase 10 remain IN PROGRESS; Phase 6 remains BLOCKED and Phase 8 integrated acceptance remains incomplete.
