# Phase 6 — Integration Governance

**Status:** IN PROGRESS  
**Master owner:** Chat 00  
**Parent baseline:** Phase 5 accepted dependency audit, commit `9dfbf4f9ebc57346fd9f16baf4fe048f0a63e2f9`  
**Contract baseline:** Landing v1.0.0 — immutable unless a versioned contract change is explicitly authorized.  
**Execution policy:** Implement and verify integration controls phasewise. Owner approvals, independent reviews and merge authorization remain deferred to the final approval pass. This phase does not authorize merging to `main`.

## 1. Purpose

Define and operationalize how independently owned workstream changes are integrated into a coherent Companion OS landing experience without duplicate implementations, protected-file conflicts, contract drift, branch-lineage damage or premature activation of privileged runtime behavior.

Phase 6 governs integration mechanics and evidence. It does not replace workstream implementation, security assessment (Phase 7), QA acceptance (Phase 8), or release governance (Phase 9).

## 2. Integration invariants

1. **Single owner per component/shared file.** Workstream ownership recorded in Phase 4 remains authoritative. Chat 00 coordinates central composition-root and cross-workstream files.
2. **Producer-owned interfaces.** Consumers integrate through published typed interfaces and frozen v1.0.0 schemas; they do not reimplement producer logic.
3. **No implicit authority.** Browser UI, avatar, voice adapter and model output cannot assign actor identity, owner, access tier, permissions, approval status or task state.
4. **Fail closed.** Missing identity, policy, capability metadata, unsupported schema, stale event or unavailable dependency must not silently enable privileged behavior.
5. **Preserve branch lineage.** Do not retarget, rebase, cherry-pick or merge a stacked PR without a fresh ancestry and changed-file review.
6. **Integration is not approval.** Technical integration evidence does not constitute owner sign-off, independent review, merge authorization or production acceptance.
7. **No mainline merge during implementation.** Keep changes reviewable on dedicated branches/PRs until the final approval pass.
8. **No false evidence.** Every claimed test/CI result must identify the exact commit SHA, command/workflow and actual conclusion.

## 3. Integration ownership

| Surface | Responsible owner | Integration rule |
|---|---|---|
| Public landing route composition and UI shell | WS-02 | Owns landing presentation and composes producer interfaces; does not duplicate auth, voice, task or capability execution logic. |
| 3D renderer, model and animation lifecycle | WS-01 | Owns renderer internals and avatar event projection; task state remains server-authoritative. |
| Intelligence gateway and task orchestration | WS-03 | Owns Landing orchestration adapter/lifecycle; canonical capability execution remains in existing agent runtime and gated by Chat 00 decisions. |
| Speech recognition/voice lifecycle | WS-04 | Owns voice adapter and transcript lifecycle; transcript confirmation submits through the normal conversation path. |
| Capability-card projection | WS-05 | Owns card presentation adapter; consumes trusted server metadata and never grants permissions. |
| Guest/principal identity and session lifecycle | WS-06 | Owns guest issuance/resolution and identity lifecycle; consumers receive trusted server-resolved actor context. |
| Independent integration/conformance tests | WS-07 | Owns independent cross-workstream test suites and integration evidence; does not silently change producer implementation. |
| Composition root, central route registration, cross-cutting integration | Chat 00 | Owns central registration and cross-workstream decisions; changes must be isolated and traceable. |

## 4. Integration sequence and gates

| Wave | Integrates | Entry conditions | Exit evidence |
|---|---|---|---|
| I-0 — Branch readiness | Existing PR stacks #37/#49, #38/#40/#42, #50/#52, plus #44/#47/#48/#51 | Fresh head/base SHA, merge-base, changed-file and stale-base audit | Branch topology record; conflicts/overlaps assigned; no unreviewed retargeting |
| I-1 — Shared foundations | WS-02 design system/shell and WS-01 renderer contract | Existing workspace routes preserved; shared-file owners confirmed | Buildable foundation candidate; route and renderer contract tests |
| I-2 — Identity boundary | WS-06 actor resolver with WS-03 consumer integration | Guest/principal actor contract implemented; guest restrictions explicit | Principal compatibility and guest-denial tests; no client-selected actor |
| I-3 — Task/runtime boundary | WS-03 gateway, lifecycle, persistence and Chat 00 route registration | Trusted actor context available; frozen API/event schemas pass | Route/auth/schema/idempotency/lifecycle evidence; capability invocation remains disabled unless separately authorized |
| I-4 — Modalities and presentation | WS-04 voice, WS-01 avatar events, WS-05 capability projection, WS-02 composition | Producer adapters stable and typed | Transcript confirmation, task-state projection, trusted card metadata and UI integration tests |
| I-5 — Integrated candidate | All producer slices + WS-07 harness | Exact candidate commit set and dependency versions recorded | Reproducible integration report, cross-workstream test results and unresolved-defect register |

A wave cannot be declared complete solely because a PR exists or its branch is mergeable. Required exit evidence must be attached to the exact candidate SHA.

## 5. Required integration manifest

For every integration candidate, record:

- candidate branch and full commit SHA;
- source PR number, workstream owner and exact head SHA for each included slice;
- base SHA and merge-base for each source branch;
- ordered integration/merge strategy and reason for any deviation from the Phase 5 stack;
- changed-file list and shared-file owner confirmation;
- frozen contract/schema version and schema blob hashes;
- backend/frontend build and test workflow run IDs, exact tested SHA and conclusion;
- feature flags/default-off status for incomplete or privileged features;
- unresolved conflicts, regressions, security questions and rollback/revert commit;
- explicit statement that integration evidence is not final approval or merge authorization.

## 6. Cross-workstream interface rules

- WS-06 is the sole producer of trusted guest/principal actor context. WS-03 and other consumers must not parse identity from client-provided fields or independently mint sessions.
- WS-03 owns server task lifecycle and event sequencing. WS-01 may render task-related visual state but cannot author task status.
- WS-04 produces user-confirmable transcript input. It does not create a second task admission or identity path.
- WS-05 projects server-provided capability metadata and policy state. It cannot infer permission from labels, model text or card visibility.
- WS-02 composes these adapters without duplicating their state machines or privileged API clients.
- WS-07 validates the seams independently and records failures without changing producer contracts unilaterally.
- Central route registration in `backend/app/main.py` remains a Chat 00-owned, separately reviewable integration change.

## 7. Known integration risks carried forward from Phase 5

- PR #37 branch comparison reported divergence against the current Phase 2 ref; verify ancestry before any combination.
- PR #48 and #51 use an older Phase 4 base and reported `mergeable=false`; reconcile explicitly, not by automatic retargeting.
- WS-01 #49 is stacked on #37; WS-02 #40/#42 are stacked on #38/#40; WS-06 #52 is stacked on #50.
- WS-03 lacks demonstrated database-atomic idempotency and durable worker recovery; guest operations remain unavailable until WS-06 resolver is integrated.
- WS-04 exact-head CI, transcript/UI integration and physical-device evidence remain open.
- WS-05 has no dedicated implementation PR in the Phase 5 inventory.
- WS-07 has architecture/fixture work but no complete integrated runtime E2E evidence.
- Shared renderer, workflow, route/bootstrap, auth and central backend registration files require explicit ownership coordination.

These are tracked integration dependencies, not silently waived.

## 8. Integration defect protocol

1. Record defect with exact candidate SHA, affected interface/file, reproducible steps, expected/actual behavior and severity.
2. Assign correction to the workstream that owns the faulty component.
3. If the defect crosses ownership boundaries, Chat 00 records the integration decision and a single accountable producer.
4. Do not patch another workstream's protected component as a shortcut.
5. Re-run the smallest relevant test, then affected integration suites, on the new exact SHA.
6. Preserve a link between defect, fix commit, verification run and candidate manifest.
7. Security/privacy/authorization defects block integration regardless of UI completeness.


## 10. Live integration audit — 2026-12-15

### 10.1 Current PR metadata and exact-head CI evidence

The following PR heads, bases and changed-file lists were freshly fetched during the Phase 6 completion attempt. SHA values are exact fetched heads; CI status is for the listed exact head and the `pull_request` event.

| PR | Workstream | Exact head SHA | Base ref | PR mergeability | Exact-head CI |
|---|---|---|---|---|---|
| #37 | WS-01 renderer | `43389d7712d6e6d07060bd12caad2aef5f003251` | `docs/landing-phase2-contracts` | mergeable=true | Run 49485172881 — FAILURE |
| #38 | WS-02 design system | `26a40226e9f77d83af520871d406b8fc769069b0` | `main` | mergeable=true | Run 49464839130 — SUCCESS |
| #40 | WS-02 shell | `42b2e1f80dcdaca8f4a3fb68aee272d06ab06f8d` | `feat/landing-phase1-design-system` | mergeable=true | Run 49466392488 — SUCCESS |
| #42 | WS-02 hero | `93134a01555e946bfc4452f6fb58b264eb573670` | `feat/landing-phase2-architecture` | mergeable=true | Run 49479879506 — SUCCESS |
| #44 | WS-03 intelligence | `28fe57e6b898a716b2f09a6eeb382df7de217fc5` | `docs/landing-phase2-contracts` | mergeable=false | Run 49490350651 — PENDING |
| #47 | WS-04 voice | `b1f20efff94a3363620ea130046bbfdc2ab390e0` | `main` | mergeable=true | Run 49490317704 — IN PROGRESS |
| #48 | WS-02 acknowledgement | `6b5c703eb0fd0574cb44b4e08391136e1585cd28` | `docs/landing-phase4-workstream-plans` (older base SHA `ec79aa2...`) | mergeable=false | No successful current integration evidence established |
| #49 | WS-01 editable model | `35ea2e13c741b3350c017e7902895309b67b7913` | `feat/ws01-phase1-3d-technology-architecture` | mergeable=true | Run 49489108852 — FAILURE |
| #50 | WS-06 identity audit | `3b23438b09097c73339d324e644db94d2661dd23` | `main` | mergeable=true | No current runtime integration evidence; documentation only |
| #51 | WS-07 QA architecture | `f64807288fa0da6ae661a1ffb467aa0d1c7cf40b` | `docs/landing-phase4-workstream-plans` (older base SHA `ec79aa2...`) | mergeable=false | No successful current integration evidence established |
| #52 | WS-06 identity architecture | `993ae5cb1492b42a36daf221824c590dc6170297` | `docs/chat06-phase0-identity-audit` | mergeable=true | Documentation only; no guest runtime acceptance |
| #56 | Chat 00 integration governance | `e44d7796d7a802d43d27f63cca58faf456a61fc5` | `docs/landing-phase4-workstream-plans` | mergeable=true | Run 49489629904 — SUCCESS |

CI conclusion is not equivalent to acceptance. A green run on #38/#40/#42 does not make the stacked landing experience integrated with WS-01/03/04/06. #56's green run verifies the governance documentation branch only.

### 10.2 Changed-file/ownership observations

- #37 touches `frontend/src/components/Companion3D.tsx`, Character Studio, Blender tooling, Playwright configuration and `.github/workflows/daily-os-ci.yml`. It is a protected shared-renderer/workflow surface and its exact-head CI is failing.
- #49 also touches `frontend/src/components/Companion3D.tsx`, Blender tooling, GLB tests and the CI workflow. It is stacked on #37 and its exact-head CI is failing; it must not be integrated independently.
- #38/#40/#42 share `frontend/src/styles.css`; #40 and #42 also form a strict route/hero stack. Their existing green runs do not validate the full cross-workstream candidate.
- #44 now includes orchestration capability and task-recovery modules/tests in addition to the gateway. It remains mergeable=false and exact-head CI is pending. This is not evidence of successful integration with trusted WS-06 actor context or central route registration.
- #47 now includes a voice conversation adapter in addition to speech recognition. Its exact-head CI is still running; transcript UI integration and physical device evidence are not established by that status.
- #48 and #51 remain based on an older Phase 4 base and report mergeable=false. No automatic retarget/rebase was performed.
- #50/#52 remain identity audit/architecture documentation; no guest-session runtime is evidenced.
- #51 remains QA architecture/fixture documentation; no integrated runtime E2E pass is evidenced.
- #56 changes only this Phase 6 plan and project status; its exact-head CI run succeeded.

### 10.3 Integration candidate decision

**No integrated runtime candidate is declared.** No branch combining the producer workstreams was created. This is deliberate: the renderer stack has failing exact-head CI, WS-03 is not yet mergeable and its run is pending, WS-04 CI is still running, WS-06 guest runtime is absent from the audited PRs, WS-05 implementation is not present in the current PR inventory, and WS-07 has no integrated E2E pass.

Creating a candidate branch by force-combining these changes would conceal known failing or unverified producer states and risk crossing protected ownership boundaries. It would not satisfy the Phase 6 exit criteria.

### 10.4 Phase 6 gate disposition

- [x] Refresh exact PR heads, bases, mergeability and changed-file sets.
- [x] Record exact-head CI state for available producer heads and governance branch.
- [x] Identify failing, pending and in-progress producer checks.
- [x] Identify stale-base and non-mergeable branches.
- [x] Record changed-file overlaps and ownership implications.
- [x] Record a no-candidate decision with explicit blocking evidence.
- [ ] Reconcile stale/diverged PR bases without unapproved retargeting.
- [ ] Resolve WS-01 exact-head CI failures and complete renderer/model stack validation.
- [ ] Complete WS-03 exact-head CI and trusted actor/router integration.
- [ ] Complete WS-04 exact-head CI and integrated voice/UI handshake.
- [ ] Implement WS-06 guest runtime and WS-05 capability projection through their owners.
- [ ] Run WS-07 cross-workstream conformance and E2E on an exact integrated candidate SHA.
- [ ] Chat 00 Phase 6 acceptance.

**Phase 6 disposition: BLOCKED — governance and live integration audit are complete, but runtime integration exit gates are not met.** No approvals were requested, no PRs were merged, and no branch was retargeted or rebased. Resume integration in dependency order when producer fixes and verification evidence are available.

## 9. Phase 6 execution checklist

- [x] Phase 6 branch created from the accepted Phase 5 documentation head.
- [x] Integration invariants and owner boundaries documented.
- [x] Integration waves and entry/exit gates documented.
- [x] Candidate integration manifest requirements documented.
- [x] Cross-workstream interface rules and defect protocol documented.
- [ ] Refresh exact PR heads/bases/changed-file sets immediately before each actual integration operation.
- [ ] Establish first integration candidate manifest with exact source SHAs and verification evidence.
- [ ] Reconcile stale/diverged PR bases without unapproved retargeting.
- [ ] Demonstrate integrated producer interfaces and Chat 00 central registration on a reviewable candidate branch.
- [ ] Record exact-SHA build/test evidence and unresolved integration defects.
- [ ] Chat 00 Phase 6 acceptance.

**Phase 6 remains IN PROGRESS.** This initial commit establishes governance and integration sequence only. It does not claim any workstream runtime has been integrated, any test has passed, any approval has been obtained, or any PR is authorized to merge.


## 11. Follow-up execution — 2026-12-15

### 11.1 Refreshed exact-head evidence

| PR | Workstream | Current exact head | Base | Mergeable | Current pull_request CI |
|---|---|---|---|---|---|
| #37 | WS-01 | `43389d7712d6e6d07060bd12caad2aef5f003251` | `docs/landing-phase2-contracts` | true | Run 49485172881 — FAILURE |
| #44 | WS-03 | `71e5722830e34315c8761acfb9510a015fd8f433` | `docs/landing-phase2-contracts` | false | No run returned for this exact SHA |
| #47 | WS-04 | `3466afc44d3b16e2e8602f4ca6f87ed2ca5aef3f` | `main` | true | Run 49490765731 — IN PROGRESS at inspection |
| #49 | WS-01 | `f36491d503d386037a6e8277ee67593decdfd111` | `feat/ws01-phase1-3d-technology-architecture` | true | Run 49490720844 — QUEUED at inspection; GLB job passed, remaining jobs pending |
| #56 | Chat 00 | `593feeb7ccb89218757d23c5db9d729bb0c86ea4` | `docs/landing-phase4-workstream-plans` | true | Run 49490480145 — SUCCESS (governance/docs branch only) |

### 11.2 Confirmed WS-01 failure root cause

Run 49485172881 has successful `companion-glb` and `backend-tests` jobs. `frontend-build` fails in the generated-GLB Playwright suite across all five configured browser projects at `frontend/tests/e2e/ws01-companion-glb.spec.ts:132`. The test submits legacy/untrusted `cueSource: "montreal-forced-aligner"` and expects `forced_alignment`, while the renderer safely downgrades it to `estimated_grapheme`. The test must not treat client-supplied provenance as verified forced alignment. Chat 00 posted the exact failure and safe expected behavior to PR #37 (comment 7727606085); WS-01 owns the test/renderer correction. No WS-01-owned files were modified by Chat 00.

### 11.3 Producer coordination actions

- PR #44: Chat 00 posted the current non-mergeable/no-exact-head-run gate and reiterated WS-06 trusted actor dependency, central route-registration ownership and fail-closed capability invocation (comment 7727606866).
- PR #47: Chat 00 posted the current exact-head CI status and transcript-confirmation, single-task-path and physical-device evidence requirements (comment 7727607929).
- PR #49: current exact-head run 49490720844 was queued at inspection; its GLB generation/validation job passed. Do not treat that partial workflow as full CI success or integrate the stacked model slice independently of #37.

### 11.4 Remaining Phase 6 gates

- [x] Refresh current exact heads and PR mergeability for #37/#44/#47/#49/#56.
- [x] Inspect the failed WS-01 job and identify the exact failing assertion/root cause.
- [x] Send ownership-respecting, actionable integration findings to WS-01, WS-03 and WS-04.
- [ ] WS-01 owner fixes provenance test expectation and obtains successful exact-head CI for #37 and #49.
- [ ] WS-03 resolves #44 branch mergeability and provides successful exact-head CI; Chat 00 then registers its router in `backend/app/main.py` only after trusted actor dependency and router contract are verified.
- [ ] WS-06 supplies guest runtime and trusted actor resolver; WS-05 supplies its implementation PR.
- [ ] WS-04 exact-head CI completes and UI transcript/voice handshake plus device evidence are supplied.
- [ ] WS-02 stacked UI branches and stale-base #48/#51 ancestry are reconciled without blind retarget/rebase.
- [ ] WS-07 runs independent contract/security/E2E suites on the exact integrated candidate SHA.
- [ ] Create and verify the integration candidate manifest; then Chat 00 Phase 6 acceptance.

**Disposition remains BLOCKED.** The first concrete producer failure is now diagnosed and assigned to its owner; producer coordination has been initiated. No source code outside Chat 00 ownership was changed, no PR was merged or retargeted, and no approval was requested. Phase 6 cannot be marked complete until the runtime candidate and exact-SHA integration evidence exist.


## 12. Latest producer refresh and Chat 00 integration slice — 2026-12-15

### 12.1 Fresh exact-head status

| PR | Workstream | Exact head | Mergeable | Exact-head PR workflow | Finding |
|---|---|---|---|---|---|
| #37 | WS-01 renderer | `43389d7712d6e6d07060bd12caad2aef5f003251` | true | 49485172881 — FAILURE | Five browser projects fail on the untrusted cue-provenance assertion; owner notified in comment 7727606085. |
| #44 | WS-03 gateway | `40f3d75168b138ea20020382e552c5000d2bbf27` | true | 49491676366 — IN PROGRESS at inspection | Producer branch now mergeable; exact-head CI still running. |
| #47 | WS-04 voice | `3466afc44d3b16e2e8602f4ca6f87ed2ca5aef3f` | true | 49490765731 — SUCCESS | CI passed; UI transcript handshake and physical-device acceptance remain separate gates. |
| #49 | WS-01 model | `f36491d503d386037a6e8277ee67593decdfd111` | true | 49490720844 — IN PROGRESS at inspection | GLB generation/validation job passed; remaining jobs not yet complete. |
| #54 | WS-05 capability discovery | `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce` | true | 49491109808 — IN PROGRESS at inspection | Frontend job passed; backend job still running. |
| #55 | WS-06 guest session | `fba080eb21318a6b51552baf8bf17bc82b28ca3c` | true | 49490258003 — FAILURE | Backend: 335 passed, 4 skipped, 1 failed; guest quota exhaustion test returns true on second consume after limit reached. Owner notified in comment 7727684957. |
| #57 | WS-07 contract conformance | `43e2e7a6fed8db13029980acd193bdec280a6638` | true | No exact-head PR workflow run returned | Owner asked to trigger/attach exact-head CI in comment 7727685606. |
| #61 | Chat 00 composition root | `4b757d06061aed68bbc1f5774cc6392a102da14c` | true | 49491791806 — QUEUED at inspection | Adds router registration and startup recovery on a branch based on current #44 head. Draft integration PR; no merge. |

#54's current head and workflow were refreshed after earlier inventory; #55 and #57 are newly surfaced runtime/conformance slices. PR #60 was closed as a superseded draft after #61 was recreated from the latest #44 head. No PR was merged.

### 12.2 Chat 00-owned composition-root implementation

Created draft PR #61: `feat/chat00-phase6-ws03-composition-integration-v2` → `feat/landing-ws03-intelligence-gateway`.

- Registers `app.landing.orchestration.router` in the FastAPI composition root.
- Keeps Landing endpoints principal-only; guest access is fail-closed until WS-06 trusted actor resolution is integrated.
- Calls the WS-03 persisted informational task recovery hook after migrations and tenant initialization. Recovery work is scheduled onto the event loop; no capability is invoked.
- Keeps canonical capability execution disabled/fail-closed.

Commit: `4b757d06061aed68bbc1f5774cc6392a102da14c`. Exact-head workflow run 49491791806 was queued at inspection. PR #61 is not merged or accepted; runtime startup behavior must be validated by its exact-head CI and integration tests.

### 12.3 Newly diagnosed WS-06 failure

PR #55 run 49490258003: frontend passed. Backend failed only `tests/test_guest_trials.py::test_guest_quota_consumption_is_atomic_and_never_exceeds_limit`. After the quota is consumed and committed, the next consume attempt incorrectly returns `True`. The suite reported 335 passed, 4 skipped and 1 failed. This is an authorization/quota correctness blocker; guest runtime cannot be integrated until fixed and reverified. Finding assigned to Chat 06 in PR comment 7727684957.

### 12.4 Current Phase 6 blockers

- [x] Discover and record the active WS-05 capability PR #54.
- [x] Discover and record the WS-06 guest runtime PR #55 and its exact quota failure.
- [x] Discover and record WS-07 conformance implementation PR #57.
- [x] Implement Chat 00-owned WS-03 route registration and startup recovery in draft PR #61.
- [ ] #37 provenance-test correction and green exact-head CI.
- [ ] #44 exact-head CI completion and #61 exact-head CI success.
- [ ] #49 exact-head CI completion and WS-01 stacked renderer/model acceptance evidence.
- [ ] #54 exact-head CI completion and capability projection contract verification.
- [ ] #55 quota atomicity fix and green exact-head CI; then trusted guest resolver integration with #44/#61.
- [ ] #57 exact-head CI and execution against the integrated candidate SHA.
- [ ] #47 UI transcript handshake and physical-device evidence.
- [ ] Reconcile remaining WS-02 stacks and run cross-workstream browser/runtime suites.
- [ ] Produce final candidate manifest with exact included source SHAs and successful verification runs.
- [ ] Chat 00 Phase 6 acceptance.

**Disposition remains BLOCKED.** A real Chat 00-owned composition-root integration slice is now committed and submitted as draft PR #61, and additional producer workstreams have appeared. Phase 6 cannot be completed while WS-01 has a failing exact-head suite, WS-06 quota enforcement fails, producer workflows remain pending, and no integrated candidate has passed WS-07 conformance/E2E. No approvals or merges were requested/performed.


## 13. Verification refresh — 2026-12-15

- WS-05 PR #54 exact head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`: workflow run 49491109808 completed **SUCCESS**. This verifies the PR's current branch CI, not cross-workstream capability-card integration.
- WS-03 PR #44 exact head `40f3d75168b138ea20020382e552c5000d2bbf27`: run 49491676366 remained **IN PROGRESS** at the latest refresh.
- WS-01 PR #49 exact head `f36491d503d386037a6e8277ee67593decdfd111`: run 49490720844 remained **IN PROGRESS** at the latest refresh.
- Chat 00 PR #61 exact head `4b757d06061aed68bbc1f5774cc6392a102da14c`: run 49491791806 remained **IN PROGRESS** at the latest refresh.
- WS-07 PR #57 still had no pull_request workflow run associated with exact head `43e2e7a6fed8db13029980acd193bdec280a6638`.
- WS-06 PR #55 exact-head quota failure remains unresolved in the evidence available to Chat 00.
- Phase 6 governance PR #56 exact head `77d913cfb410b253892fe4cef00c4826f64633f7`: run 49491897744 was **QUEUED** at the latest refresh.

The WS-05 CI gate is now green. The remaining blockers prevent integrated candidate acceptance; Phase 6 remains **BLOCKED**.


## 14. Exact-head verification refresh — 2026-12-15 (latest)

| PR | Exact head | Latest PR workflow | Current finding |
|---|---|---|---|
| #37 | `43389d7712d6e6d07060bd12caad2aef5f003251` | 49485172881 — FAILURE | GLB and backend jobs pass; generated-GLB Playwright test fails on all five projects at `ws01-companion-glb.spec.ts:132` because the test expects untrusted client provenance to become `forced_alignment`. Owner notified in #37 comment 7727840336. |
| #44 | `40f3d75168b138ea20020382e552c5000d2bbf27` | 49491676366 — SUCCESS | Producer branch CI is green; composition integration is represented separately by #61. |
| #47 | `6bead2fa85c889d5c0a1ab532fdaf4e8cc449967` | 49490765731 — SUCCESS | Current PR head differs from the prior snapshot; UI transcript handshake and physical-device evidence remain outstanding. |
| #49 | `f36491d503d386037a6e8277ee67593decdfd111` | 49490720844 — SUCCESS | Stacked model branch CI is green; dependent renderer acceptance and physical/model evidence remain open. |
| #54 | `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce` | 49491109808 — SUCCESS | Isolated capability discovery CI green; integrated metadata-only projection/policy conformance remains to be tested. |
| #55 | `fba080eb21318a6b51552baf8bf17bc82b28ca3c` | 49490258003 — FAILURE | Backend quota test still fails at `tests/test_guest_trials.py:53`: over-limit consume returns True; 335 passed, 4 skipped, 1 failed. Owner notified in #55 comment 7727840998. |
| #57 | `43e2e7a6fed8db13029980acd193bdec280a6638` | No PR workflow run | Exact-head CI and integrated-candidate conformance still missing. Owner notified in #57 comment 7727842472. |
| #61 | `4b757d06061aed68bbc1f5774cc6392a102da14c` | 49491791806 — FAILURE | Frontend passes; backend fails stale WS-03 test `test_landing_router_is_not_registered_until_central_composition_approval` because the now-registered route returns 200 instead of the obsolete expected 404. WS-03 owner notified in #44 comment 7727841803. |
| #56 | `65dd2dfcd04838a8946f7938e374e4c1fe1484bc` | 49491897744 — CANCELLED | Governance docs PR remains open/draft; runtime integration evidence is tracked independently. |

All nine PRs remain open and unmerged; all report mergeable=true at this refresh. Exact-head run results supersede earlier pending/queued snapshots above. No owner-owned source files were modified by Chat 00, and no approvals or merges were performed.

### Current disposition

**Phase 6 remains BLOCKED.** The Chat 00 composition-root slice exists but its exact-head backend test is red until the WS-03-owned obsolete 404 expectation is corrected while preserving auth checks. WS-01 provenance test and WS-06 quota enforcement are also red; WS-07 exact-head CI is absent. Green isolated CI on #44/#47/#49/#54 is not an integrated candidate acceptance. No exact integrated candidate manifest or successful independent conformance/E2E run exists yet.

### Next execution gates

- [ ] WS-01 corrects provenance assertion without weakening renderer trust boundary; new #37 exact-head CI green.
- [ ] WS-03 updates obsolete router-registration test and reruns #61 exact-head CI green.
- [ ] WS-06 fixes atomic quota exhaustion and obtains green #55 exact-head CI before guest resolver integration.
- [ ] WS-07 runs exact-head CI and conformance/security/E2E against a pinned integrated candidate SHA.
- [ ] Verify WS-02 stack ancestry/overlap and WS-04 transcript/device handshake evidence.
- [ ] Produce candidate manifest, exact included source SHAs and exact-SHA test evidence; only then accept Phase 6.


## 15. Implementation refresh — 2026-12-15 (Chat 00)

This refresh supersedes earlier head/status snapshots above where the same PR is listed. PR metadata and exact-commit `pull_request` workflow associations were re-fetched from GitHub.

| PR | Workstream | Current fetched head | Base | Current exact-head workflow evidence | Integration disposition |
|---|---|---|---|---|---|
| #37 | WS-01 renderer | `43389d7712d6e6d07060bd12caad2aef5f003251` | `docs/landing-phase2-contracts` | 49485172881 — FAILURE | Provenance assertion remains a producer-owned blocker; no new head observed. |
| #44 | WS-03 gateway | `50ab4d969f1a87be3a923c4117a6a2592fb57ce9` | `docs/landing-phase2-contracts` | 49493180109 — PENDING | Producer head advanced; do not assume the older green run validates this SHA. |
| #47 | WS-04 voice | `4b06e8282a889cc51aa3b706748ea1934b28b361` | `main` | 49492868350 — IN PROGRESS | Transcript/UI handshake and physical-device evidence are not established. |
| #49 | WS-01 model | `f36491d503d386037a6e8277ee67593decdfd111` | `feat/ws01-phase1-3d-technology-architecture` | 49490720844 — SUCCESS | Stacked on #37; isolated green CI does not clear the renderer dependency. |
| #54 | WS-05 capability cards | `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce` | `main` | 49491109808 — SUCCESS | Isolated CI only; integrated projection/policy conformance still required. |
| #55 | WS-06 guest runtime | `fba080eb21318a6b51552baf8bf17bc82b28ca3c` | `feat/chat06-phase1-identity-architecture` | 49490258003 — FAILURE | Quota exhaustion failure remains; trusted actor resolver must not be enabled on this evidence. |
| #57 | WS-07 conformance | `43e2e7a6fed8db13029980acd193bdec280a6638` | `docs/landing-phase2-contracts` | No exact-head PR workflow returned | Conformance runner itself also records undiscovered CI execution and SemVer schema-pattern follow-through. |
| #61 | Chat 00 composition | `4b757d06061aed68bbc1f5774cc6392a102da14c` | `feat/landing-ws03-intelligence-gateway` at older base `40f3d75168b138ea20020382e552c5000d2bbf27` | 49491791806 — FAILURE | Stale WS-03 test expects 404 after intentional router registration; WS-07 independently confirmed the same conflict. New #44 head requires ancestry reconciliation before updating #61. |
| #56 | Chat 00 governance | `77527df7f473e2b5499a2460f665233a586d58c8` | `docs/landing-phase4-workstream-plans` | 49492669960 — SUCCESS | Governance documentation CI only; no runtime acceptance. |

### 15.1 Actual Chat 00 implementation in this phase

- Draft PR #61 owns the only Chat 00 source change: central registration of the WS-03 Landing router and startup recovery scheduling for persisted informational tasks in `backend/app/main.py`.
- Guest operations remain principal-only/fail-closed pending a verified WS-06 server-resolved actor contract.
- Canonical capability execution remains disabled; no UI/model/card can confer authority.
- PR #61 is intentionally not rebased or retargeted yet. Its base is the earlier WS-03 SHA while #44 has advanced to `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`. A new compare/changed-file/merge-base audit is required before safely carrying the Chat 00 composition commit forward.
- WS-03 and WS-07 have both identified the obsolete pre-composition 404 test. The correction remains in WS-03-owned tests; Chat 00 will not edit them.

### 15.2 Phase 6 implementation work still open

- [x] Implement the Chat 00-owned composition-root registration and startup recovery slice in PR #61.
- [x] Preserve principal-only routing and keep guest access fail-closed.
- [x] Keep capability invocation disabled until canonical registry/policy integration is verified.
- [x] Refresh exact PR heads and workflow evidence for #37/#44/#47/#49/#54/#55/#57/#61/#56.
- [ ] Reconcile #61 with the latest #44 ancestry and rerun exact-head CI after WS-03 updates its stale composition test.
- [ ] Resolve #37 provenance test and #55 quota correctness failures in their owning workstreams.
- [ ] Obtain exact-head CI for #57 and execute its independent suite against a pinned integrated candidate.
- [ ] Reconcile WS-02 stacked branch ancestry and changed-file overlaps without blind retargeting.
- [ ] Complete WS-04 UI transcript handshake and physical-device verification.
- [ ] Build the candidate manifest and run integrated backend/frontend, contract, security and E2E suites against the exact candidate SHA.

**Disposition: BLOCKED.** The Chat 00 composition slice is implemented, but the complete integration candidate cannot safely be assembled or accepted while producer heads are failing/pending/unverified and no exact-SHA independent integrated conformance/E2E result exists. No PR was merged, rebased or retargeted, and no owner approval was requested.


## 16. Composition candidate v3 — 2026-12-15

- Compared WS-03 base `40f3d75168b138ea20020382e552c5000d2bbf27` with its current producer head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`: producer is six commits ahead, zero behind. The six-commit file set does not include `backend/app/main.py`.
- Created Chat 00 branch `feat/chat00-phase6-ws03-composition-integration-v3` directly from exact WS-03 head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`, then applied only the Chat 00-owned `backend/app/main.py` router-registration and informational-task-recovery change.
- New draft PR #69: `c61e87b832c79e5fd54131fb871b58bba4a3557e` → `feat/landing-ws03-intelligence-gateway`. Compare confirms exactly one commit ahead and exactly one changed file: `backend/app/main.py` (16 additions, zero deletions).
- Superseded draft PR #61 was closed unmerged after the v3 candidate was created. No merge to main occurred.
- No `pull_request` workflow run was returned for #69's exact head at the time of this check. #44 exact-head CI was still pending at run 49493180109. The known WS-03 pre-composition 404 assertion is still present in the fetched producer test file and remains an explicit expected integration failure until WS-03 updates its owned test.
- Guest access remains fail-closed; capability execution remains disabled. The v3 branch improves ancestry hygiene but does not complete runtime integration or Phase 6 acceptance.

**Phase 6 remains BLOCKED.** The composition change is now based directly on the current WS-03 producer head, but exact-head CI, producer fixes, WS-06 trusted actor/quota integration, WS-07 integrated conformance and the complete candidate manifest remain outstanding.


## 17. Live integration execution refresh — 2026-12-15

This section supersedes earlier snapshots above for the same PRs. All statuses below were freshly fetched from GitHub using each PR's exact current head SHA.

| PR | Workstream | Exact head SHA | Exact-head pull_request CI | Current finding |
|---|---|---|---|---|
| #37 | WS-01 renderer | `43389d7712d6e6d07060bd12caad2aef5f003251` | 49485172881 — FAILURE | GLB and backend jobs pass; frontend generated-GLB Playwright acceptance fails on the untrusted cue-provenance expectation. |
| #44 | WS-03 intelligence | `50ab4d969f1a87be3a923c4117a6a2592fb57ce9` | 49493180109 — FAILURE | Frontend passes; backend suite fails in its test step. The known pre-composition test still expects the Landing route to be absent (404), conflicting with the Chat 00 composition registration. WS-03 owns updating the stale assertion while preserving authorization checks. |
| #47 | WS-04 voice | `4b06e8282a889cc51aa3b706748ea1934b28b361` | 49492868350 — SUCCESS | CI is green on this head; transcript confirmation/UI handshake and physical-device evidence are still not established. |
| #49 | WS-01 model | `f36491d503d386037a6e8277ee67593decdfd111` | 49490720844 — SUCCESS | Stacked on #37; cannot clear the failing renderer dependency by itself. |
| #54 | WS-05 capability discovery | `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce` | 49491109808 — SUCCESS | Isolated CI only; integrated trusted-metadata/policy projection still needs validation. |
| #55 | WS-06 guest runtime | `6ad079a1335086b55ecc5b54057dc04a616e792b` | 49494059299 — SUCCESS | The previously reported quota exhaustion failure is no longer present on this newer head. This is CI evidence, not yet proof that a trusted actor resolver contract has been integrated into WS-03. |
| #57 | WS-07 conformance | `43e2e7a6fed8db13029980acd193bdec280a6638` | No exact-head `pull_request` workflow run returned | Independent conformance suite has not been evidenced on the current head or an integrated candidate. |
| #69 | Chat 00 composition | `c61e87b832c79e5fd54131fb871b58bba4a3557e` | 49494324988 — FAILURE | Frontend passes; backend suite fails in its test step. The known WS-03 stale 404 assertion remains the identified integration conflict. |
| #56 | Chat 00 governance | `b9e222ba4895e63ff2f4ec5fe3130a93e9e20048` | 49494394805 — IN PROGRESS at refresh | Documentation/governance CI only; not runtime acceptance. |

### 17.1 Chat 00 composition implementation

- Active draft PR #69 is based directly on the exact WS-03 producer head `50ab4d969f1a87be3a923c4117a6a2592fb57ce9`.
- Its single changed file is Chat 00-owned `backend/app/main.py`; the change registers the WS-03 router and schedules recovery of persisted informational tasks during application startup.
- Guest routes remain principal-only/fail-closed until a trusted WS-06 server-resolved actor context is verified and integrated.
- Canonical capability execution remains disabled. No parallel registry or executor is introduced.
- Superseded PR #61 is closed unmerged. No PR was merged, rebased or retargeted.

### 17.2 Current blocker ownership

- WS-01 owns the failing cue-provenance test correction in #37; Chat 00 will not edit WS-01 files.
- WS-03 owns correcting its obsolete pre-composition 404 test in #44 while retaining auth/authorization assertions; Chat 00 will not edit WS-03 tests.
- WS-04 must provide transcript/UI handshake and physical-device evidence beyond green CI.
- WS-05 must demonstrate trusted metadata-only capability projection against integrated policy state.
- WS-06's newer #55 head has green exact-head CI; WS-03 still needs the trusted actor resolver consumer integration and negative guest authorization evidence.
- WS-07 must produce exact-head CI and run independent conformance/security/E2E against the pinned integrated candidate, not merely its isolated branch.
- WS-02 stacked ancestry/overlap and the complete candidate manifest remain unverified.

### 17.3 Gate disposition

- [x] Refresh exact current heads and exact-head workflow associations for #37/#44/#47/#49/#54/#55/#57/#69/#56.
- [x] Inspect job-level conclusions for #37/#44/#55/#69/#56.
- [x] Confirm the #55 quota-fix head now has successful exact-head CI.
- [x] Record the #44/#69 backend integration failure and assign the stale-test correction to WS-03.
- [x] Preserve the single-owner boundary; no producer-owned source/test files changed.
- [ ] Resolve WS-01 provenance test and obtain green #37 CI; validate #49 only on its proper stack.
- [ ] WS-03 corrects the stale 404 assertion and obtains green exact-head CI on #44 and #69.
- [ ] Verify and integrate WS-06 trusted actor resolver with guest A0 restrictions and principal compatibility tests.
- [ ] Complete WS-04 UI/device evidence and WS-05 integrated projection tests.
- [ ] Reconcile WS-02 branch ancestry/overlaps without blind retargeting.
- [ ] Obtain WS-07 exact-head CI and independent integrated-candidate conformance/security/E2E evidence.
- [ ] Publish candidate manifest with exact source SHAs, contract/schema hashes, tested candidate SHA, workflow IDs and unresolved-defect register.
- [ ] Chat 00 Phase 6 acceptance.

**Phase 6 disposition: BLOCKED.** The integration audit and Chat 00 composition slice are implemented, but no integrated candidate satisfies the exit gates. Phase 7 must not start. Owner approvals, reviews and merge authorization remain deferred to the final pass.
