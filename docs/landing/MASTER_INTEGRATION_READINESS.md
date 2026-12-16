# Master Integration Readiness — Chat 02

**Status: BLOCKED — coordination register complete; integrated acceptance is not granted.**  
**Last repository audit:** 2026-12-16 (UTC).  
**Governance:** no PR approval, merge, production deployment, or release authorization is included in this report.

## Purpose and acceptance rule

This register coordinates WS-00 through WS-07. A workstream's implementation completion or isolated CI pass is not equivalent to integrated product acceptance. Final acceptance requires a single identified candidate SHA, synchronized dependency lineage, passing required CI on that exact candidate, cross-workstream security and behavior evidence, and owner sign-off for any human/device-only gates.

## Workstream register

| Chat | Ownership | Last recorded evidence | Master status |
|---|---|---|---|
| 00 | Composition root, router registration, governance, shared CI orchestration | PR #75 head `71ffe21b584a4f50512a268fbab5312e2a442dd3`; Actions run #49694271133 passed (backend, frontend, WS-07 real-composition suite) | Draft composition CI verified; formal acceptance pending |
| 01 | Companion renderer, assets, animation, renderer QA | PR #95 head `35cb320e301a02996379858410833f18f51516c7`; run #49578127192 passed; 330 backend, 28 frontend unit tests, GLB viewer acceptance and frontend build | Implementation phases 0–12 and cumulative hosted CI complete; physical-device visual calibration not claimed |
| 02 | Master integration coordination and final evidence consolidation | This report and ownership/dependency register | Coordination artifact in progress; final acceptance blocked |
| 03 | Landing Intelligence gateway, orchestration, producer security and recovery | PR #44 head `ac3a21aa642c1f9a68344d3a80f2a86758ff1922`; run #49638297989 passed (backend 458 passed/4 skipped, migration and live sandbox/OCR suites, frontend build) | Producer branch evidence green; must be retested on synchronized integrated candidate |
| 04 | Voice runtime, neural VAD, duplex/barge-in, chunked TTS | PR #90 head `a8025c018bb1212125595609dabbbebb81381109`, run #49571378628 passed; PR #92 head `e402dc83684d5ad802f4ac56d2dac7888a5d188b`, run #49580233456 passed | Implementation CI evidence green; end-to-end full-duplex/avatar acceptance pending |
| 05 | Capability discovery and registry integration | PR #54 head `8df9d336874f84dc90e09d0a941dfd5379e5bcfa`; run #49568419063 passed; phases 0–16 reported complete | Implementation CI evidence green; canonical registry verification in composed app pending |
| 06 | Guest identity, conversion, trusted actor binding and tenant isolation | PR #80 head `4fc4b21d4ce600ac2a9a65c56d42af48331f5903`, run #49568103951 passed; PR #87 head `154f256eded51a26c11eb42e23e3d76ce08b6e2e`, run #49569387635 passed | Implementation/security CI evidence green; trusted guest actor integration with Landing pending; guest execution remains fail-closed |
| 07 | Independent composition, integration conformance and release-evidence tests | PR #85 head `5dd99fe4ac0d1a41bfeea50f7c97a508baaf5e0d`, run #49583093810 failed; PR #94 head `f043e1ad0a7f20653bea5af9cb700742182df297`, run #49631535734 failed | Open blocker; conformance and release gates not yet green |

## Verified blockers and ownership

### INT-07-01 — WS-07 composition test branch is stale

- PR #85 / run #49583093810: frontend job passed; backend and Landing integration jobs failed.
- The composition assertion inspected `app.routes` and did not see `/api/v1/landing/session`. The newer PR #94 suite correctly exercises HTTP dispatch through `TestClient(app)`.
- The corrected real-composition test is present in PR #94 and was pinned by Chat 00's workflow.
- Owner: Chat 07. Keep the real HTTP dispatch test; do not revert to internal route-table introspection.

### INT-07-02 — WS-07 Phase 5 full backend suite fails on an outdated stacked lineage

- PR #94 / run #49631535734: frontend-build passed; Landing integration passed (2 tests); backend suite failed (5 failed, 393 passed, 4 skipped).
- The failures are three orchestration tests blocked by the descriptor validation guard, the old router-governance assertion expecting HTTP 404 (actual composed behavior is 200 under decision `GOV-LANDING-ROUTER-001`), and a task-recovery skipped-count assertion.
- The old 404 assertion conflicts with the explicit Chat 00 governance decision authorizing router registration for draft integration testing.
- Chat 03's later producer PR #44 run #49638297989 passed its backend suite, indicating PR #94's stacked producer/test lineage is stale relative to the current producer evidence. The recovery assertion likewise must be checked against the current producer implementation, not “fixed” by weakening recovery behavior.
- Owner: Chat 07 to synchronize its stacked conformance branch and rerun against current Chat 00/Chat 03 lineage. Chat 03 owns any producer-code defect if one remains after synchronization.
- Do not remove descriptor validation, approval enforcement, step-up requirements, A4 denial, fail-closed behavior, or tenant boundaries to make tests pass.

### INT-06 — Exact-candidate release evidence is not ready

- PR #94 implements a schema/validator and deliberately blocked starter manifest.
- No manifest may claim readiness until all mandatory evidence is present and bound to one exact candidate SHA, including integrated E2E, guest boundary, capability policy, task streaming/reconnect, voice/Companion lifecycle, security/privacy, accessibility/resilience, durability/concurrency and supported-device matrix.
- Owner: Chat 07; dependent workstream owners supply their evidence. Chat 02 consolidates it.

### INT-03 — Voice/renderer end-to-end acceptance

- Chat 04's implementation CI and Chat 01's cumulative renderer CI are green on their respective branch heads.
- This does not establish integrated full-duplex barge-in, streaming TTS, speech-driven avatar lifecycle, interruption/recovery, or physical-device behavior.
- Owners: Chat 04 (voice runtime) and Chat 01 (renderer behavior); Chat 07 owns independent cross-workstream tests.

### INT-04 — Capability discovery in composed application

- Chat 05's phases 0–16 implementation CI is green.
- Canonical registry discovery and policy-safe capability presentation must still be verified through the composed app on the eventual candidate SHA.
- Owner: Chat 05; Chat 00 supplies composition; Chat 07 supplies independent integration evidence.

### INT-02 — Trusted guest identity integration

- Chat 06 implementation/security CI is green, but the trusted guest-session actor resolver is not yet proven end-to-end with Landing.
- Guest access must remain principal-only/fail-closed until trusted actor binding, tenant isolation, conversion/revocation and non-disclosure are verified.
- Owners: Chat 06 (identity binding), Chat 03 (Landing integration), Chat 07 (independent conformance).

### INT-01 — Synchronized composition and CI

- Chat 00 PR #75 exact-head run #49694271133 passed all three required jobs: backend-tests, frontend-build and landing-integration.
- This is draft integration CI only, not formal acceptance or release authorization.
- Owner: Chat 00 for composition/workflow wiring; Chat 07 for independent conformance.

## Required execution order

1. Chat 07: synchronize PR #85/#94 stacked test lineage to the current Chat 00 composition and Chat 03 producer heads; fix only WS-07-owned tests/harness; preserve security assertions.
2. Chat 03 + Chat 06: complete trusted guest actor binding and verify tenant isolation; keep guest execution disabled until proven.
3. Chat 04 + Chat 01: run full-duplex voice/Companion lifecycle and device acceptance; record device matrix and limitations.
4. Chat 05 + Chat 00: verify canonical capability registry and policy behavior through the composed application.
5. Chat 07: run the full cross-workstream conformance suite and populate release evidence against one frozen candidate SHA.
6. Chat 00: rerun synchronized backend, frontend and real-composition CI on that exact candidate.
7. Chat 02: independently reconcile every required gate, record owner sign-offs, and issue the final accept/reject decision.

## Non-negotiable release gates

- All required CI jobs pass on the same exact candidate SHA.
- No unresolved failing tests, skipped required gates, or stale branch lineage.
- Principal/guest separation, tenant isolation, capability approval/policy, descriptor validation, A3 step-up, A4 denial, cancellation/recovery safety and fail-closed execution remain intact.
- Voice, renderer, capability registry and Landing flows pass integrated tests.
- Required accessibility, resilience, concurrency/durability, privacy/security and supported-device evidence is recorded.
- Release manifest validates with `--require-ready` for that exact candidate SHA.
- Human/device-only checks are explicitly signed off; hosted CI is not represented as a substitute.

## Current decision

**Master integration is NOT ACCEPTED and is NOT RELEASE-READY.** The coordination register is complete enough to drive execution, but the blockers above remain. This report does not authorize approval, merge, deployment, production enablement, or release.


## 2026-12-16 follow-up audit — synchronization feasibility

A fresh GitHub comment audit of PRs #42, #44, #54, #75, #87, #92 and #95 found **no producer-owner replies** to the outstanding contract requests. Comments from the coordination account and Cloudflare automation are not owner confirmations.

### Public Landing shell lineage

GitHub compare for Chat 00 composition head `71ffe21b584a4f50512a268fbab5312e2a442dd3` against Chat 02 public-shell head `93134a01555e946bfc4452f6fb58b264eb573670` reports:
- `diverged`, common merge base `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`;
- public-shell head is 30 commits ahead and 203 commits behind the composition head;
- 12 changed paths in the public-shell side of the comparison, including `frontend/src/AppRouter.tsx`, `frontend/src/landing/LandingExperience.tsx`, `frontend/src/landing/LandingCompanionStage.tsx`, `frontend/src/main.tsx`, `frontend/src/styles.css`, `frontend/wrangler.jsonc`, and browser tests.

This is not a fast-forward synchronization. The shell's `AppRouter.tsx`, entrypoint, global styles and route tests must be reconciled against the current integrated frontend, not copied wholesale. Chat 02 owns the shell; Chat 00 owns backend composition; Chat 01 owns renderer internals; Chat 07 owns independent browser tests. A composed candidate should be created only after Chat 02/00 confirm the integration target and the owner of each overlap.

### Voice/avatar lineage

The Chat 04 PR #92 head `e402dc83684d5ad802f4ac56d2dac7888a5d188b` compared with Chat 00 PR #75 head `71ffe21b584a4f50512a268fbab5312e2a442dd3` is also `diverged` (102 commits ahead, 203 behind, common merge base `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`). The WS-01 PR #95 head is likewise diverged (176 ahead, 203 behind). This reinforces that isolated CI runs do not represent one synchronized tree. Chat 04 and Chat 01 have not yet supplied the requested versioned playback-clock/viseme bridge contract. Do not forward voice metadata through the renderer's existing speak event because it can start a second audio source.

### Capability and guest contract status

- Chat 05's `catalogueAdapter.ts` is explicitly a presentation-only consumer of the Landing v1.0.0 response. WS-03's `CanonicalCapabilityRegistry` is a protocol; the inspected Chat 00 `AGENTS` and `TOOL_PERMISSIONS` are not equivalent canonical registry implementations. No registry owner or concrete API has been confirmed. Empty catalogue and suggest-only execution remain the safe behavior.
- Chat 06's `require_guest_access` returns `guest_id`, while WS-03's trusted actor mapper expects `guest_session_id`. The narrow adapter must derive that field solely from the trusted resolver result. Guest-specific Landing storage/worker isolation is still absent in the inspected WS-03 router path; guest remains disabled.

### Execution decision

No cross-branch integration branch was created in this audit: the public shell and voice/avatar branches are substantially diverged, overlap shared frontend files, and the responsible producers have not confirmed the synchronization contract. Creating a synthetic candidate now would risk silently taking ownership of Chat 02/01/04 changes. Next safe action is owner-confirmed shell synchronization and voice bridge contract, followed by a draft integration candidate and exact-SHA CI. All PRs remain open/unmerged; no approval, merge or deployment is authorized.


## 2026-12-16 — first synchronized public-shell draft candidate

A first-pass integration experiment is now available as [PR #98](https://github.com/DHRITII-AS11/companion-os/pull/98).

- Branch: `integration/chat02-public-shell-chat00-candidate-v1`
- Base: Chat 00 PR #75 exact head `71ffe21b584a4f50512a268fbab5312e2a442dd3`
- Candidate head: `a5b0e9649e4c1c6f73b9cee7c88f03bcf8b52507`
- Scope: Chat 02 public route selection, LandingExperience, lazy/reduced-motion Companion presentation adapter, landing design tokens/isolated styles, public/authenticated route browser tests, and frontend entrypoint routing.
- Workspace routes `/app` and legacy root hash routes remain behind the existing `AuthGate`. Renderer internals are not modified.

Exact-head workflow evidence:
- Push run `49699074569` was created for candidate SHA `a5b0e9649e4c1c6f73b9cee7c88f03bcf8b52507`.
- At this report update, `landing-integration`, `frontend-build` and `backend-tests` were still in progress. No pass/fail conclusion is claimed.

PR #98 remains draft/open/unmerged. This is not yet the final integrated candidate: Chat 01's latest renderer branch, Chat 04 voice/avatar bridge, Chat 06 guest actor integration, and the concrete canonical capability registry are not yet included or verified. The candidate must not be approved, merged, deployed or described as release-ready based on this partial composition.


## 2026-12-16 — Guest A0 integration candidate and CI correction

### Corrected migration finding

The earlier audit statement that Chat 06 had no guest-trial migration was too broad: it inspected only the incremental patch of PR #87 and missed the migration work inherited from earlier stacked Chat 06 phases. PR #55 introduced the guest-trial foundation; PR #59 introduced guest-owned trial data. The current cross-workstream candidate, PR #100, explicitly carries forward these ordered migrations on the current Chat 00 composition base:

- `0012_guest_trial_foundation` revises `0011_business_proactive_security` and creates `guest_trials`, `guest_sessions`, and `guest_quotas`.
- `0013_guest_trial_data` revises `0012_guest_trial_foundation` and creates `guest_trial_records`.
- `backend/migrations/env.py` registers the guest models; `0001_initial_schema.py` excludes these tables from baseline creation so the ordered revisions own their lifecycle.

### Current guest integration candidate

- PR #100: [integration: synchronize WS-03 with Chat 06 guest A0 identity](https://github.com/DHRITII-AS11/companion-os/pull/100)
- Branch: `integration/chat03-chat06-guest-a0-v1`
- Base: Chat 00 PR #75 exact head `71ffe21b584a4f50512a268fbab5312e2a442dd3`.
- Candidate head before the latest CI correction: `34f6c3c3e6483cc4331783082399ede789df5ef7`; the branch subsequently advanced to `39899c85caf211de47fa893d5035debd2220d739` and then received the CI correction commit below.
- The candidate carries WS-03 files from producer head `ac3a21aa642c1f9a68344d3a80f2a86758ff1922` and Chat 06 identity code from head `a672c94a3e351b6a4ef5400cdb0978294abefc7b`.
- It adds a trusted resolver-to-actor adapter, identity-only `GET /api/v1/landing/guest/session`, guest route composition on this draft candidate, and worker/recovery guards that prevent guest IDs from entering principal task processing.
- Guest access remains A0/identity-only: no guest task execution, model access, tools, agents, uploads, integrations, or principal-owned Resource persistence. `GUEST_TRIAL_ENABLED=False` remains fail-closed.

### Exact CI result and correction

- Workflow run `49703559325` checked out PR merge commit `29ed378c6a4798688185bd7a3e94d40ab7a10661`: frontend-build PASS; landing-integration PASS; backend-tests FAIL with 475 passed, 4 skipped, 1 failed.
- The sole failure was `test_production_configuration_fails_closed`: the legacy test settings object omitted newly added guest-trial settings, and production validation defaulted those absent attributes to zero before reaching the expected encryption-key assertion.
- Fix committed to the integration branch as `bca54e2d10e662c66bb6a2b989abf7098e1c19ab`: use the same bounded guest configuration defaults as the application Settings model when an optional settings object omits those fields. No validation ranges, security checks, or guest permissions were relaxed.
- Fresh exact-commit push run `49704187722` and PR run `49704199072` were triggered for the correction. At the time of this update, final job completion is not yet verified; the guest integration gate remains **CI verification pending** until backend-tests, frontend-build and landing-integration pass on the latest exact PR head.

### Ownership and release boundary

PR #100 is a draft integration candidate only. Chat 00 owns the composition root and workflow; the guest router registration is isolated to this candidate and still requires Chat 00 review/acceptance. Chat 06 owns guest credential/session lifecycle and schema semantics; Chat 03 owns Landing actor adaptation and worker boundaries. GOV-LANDING-ROUTER-001 remains preserved. No approval, merge, deployment, production guest enablement, or release authorization is granted.


### Follow-up correction — preserve strict production configuration validation

The first CI remediation experiment briefly changed missing guest-setting fallbacks in production validation. That approach was reverted because missing guest configuration must remain fail-closed. The correct fix is test-only: integration commit `39899c85caf211de47fa893d5035debd2220d739` updates `backend/tests/test_services.py` to supply the explicit bounded guest-trial settings expected by the production configuration validator. Commit `2c3d2e9002931d0f44d8749830a53d8538198ded` restores strict zero-default validation for absent settings. Fresh push run `49704457552` and PR run `49704463223` are pending on this exact head; no green CI claim is made yet.


## 2026-12-16 — Chat 03 × Chat 06 guest A0 integration verified

### Producer workstream evidence

- Chat 03 / WS-03 PR #44 remains open and unmerged at producer head `ac3a21aa642c1f9a68344d3a80f2a86758ff1922`. Its exact-head CI evidence remains green: main backend suite 458 passed, 4 skipped; PostgreSQL migrations 5 passed; live sandbox 3 passed; live OCR 1 passed; frontend build passed.
- Chat 06 PR #87 remains open and unmerged at producer head `a672c94a3e351b6a4ef5400cdb0978294abefc7b`. Exact-head run `49701648297` passed frontend-build and backend-tests; backend suite 354 passed, 4 skipped; PostgreSQL migrations 5 passed. This includes the trusted guest resolver's session-row binding and worker revalidation helper.

### Synchronized integration candidate

- PR #100: `integration: synchronize WS-03 with Chat 06 guest A0 identity`
- Branch: `integration/chat03-chat06-guest-a0-v1`
- Base: Chat 00 PR #75 exact composition head `71ffe21b584a4f50512a268fbab5312e2a442dd3`
- Current head: `2cdd964a879248a0b28115c9be295b18b716f4da`
- PR state: **open, draft, unmerged, mergeable**.
- Exact-head workflow run: `49704776485` — **SUCCESS**:
  - `backend-tests`: 476 passed, 4 skipped, 1 warning.
  - PostgreSQL migration integration: 5 passed.
  - Live Docker sandbox: 3 passed.
  - Live OCR: 1 passed.
  - `frontend-build`: 28 Playwright/browser/accessibility tests passed; UX contract smoke checks passed for 18 navigation destinations; production build passed.
  - `landing-integration`: 2 passed.

### Implemented boundary

- Chat 06's trusted `require_guest_access` result is adapted into a typed `guest_trial_user` actor; guest ID, session-row ID and principal ID remain distinct.
- Added identity-only `GET /api/v1/landing/guest/session` and composed the guest-trial router on this draft integration branch.
- Added ordered migrations `0012_guest_trial_foundation` → `0013_guest_trial_data` after Chat 00's `0011_business_proactive_security` head; Alembic metadata registration and baseline exclusions are synchronized.
- Principal task processing rejects IDs that do not resolve to an active `UserIdentity`; task recovery selects only active principal-owned rows. Regression tests prove guest-owned rows cannot enter principal worker/recovery paths.
- Guest policy remains **A0 / identity-only**. Model access, guest tasks, tools, agents, uploads, external integrations and principal-owned Resource persistence remain disabled. `GUEST_TRIAL_ENABLED=False` remains fail-closed.
- A browser smoke-test race was corrected in the integration candidate by polling the owner-scoped goal list after the successful create response; no production UI behavior was relaxed.

### Acceptance boundary

The Chat 03 × Chat 06 guest identity integration is implementation-complete and exact-head CI-green on PR #100. It is **not** a formal merge/production acceptance. Chat 00 must review the candidate composition-root registration; guest execution remains disabled; all other Master Integration blockers (canonical capability registry, combined voice/avatar acceptance and remaining workstream synchronization) remain open. No approval, merge, deployment or production enablement is authorized.


### Guest A0 candidate — expanded composition and migration acceptance tests

The earlier frontend failure was isolated to the existing Growth goal browser smoke assertion in `frontend/tests/platform-smoke.spec.ts`; PR #100 does not change frontend files. The failed frontend job was rerun on the same parent candidate SHA and passed. Exact rerun attempt for `2c3d2e9002931d0f44d8749830a53d8538198ded`, workflow run `49704463223`:

- `frontend-build`: PASS (browser acceptance and production build passed on retry).
- `backend-tests`: PASS (backend suite, SQLite migration suite, PostgreSQL migration integration suite all passed).
- `landing-integration`: PASS.

Two additional explicit guest acceptance tests were then added:

- `backend/tests/test_guest_trials.py` now exercises the actual composed `app.main:app` guest-to-Landing endpoint using a real guest token, asserts the A0 identity-only policy, and verifies revocation immediately blocks the Landing guest endpoint.
- `backend/tests/test_guest_migrations.py` asserts fresh Alembic upgrade creates all four guest tables, guest-only foreign keys, no principal `owner_id` columns, and the allowlisted trial-note check constraint.

The expanded candidate head is `eb0145ed2f35bd2ee91b5eb3d299a358edb75879`. Fresh push run `49705612110` and PR run `49705618994` are pending. The previous green run applies only to parent SHA `2c3d2e9002931d0f44d8749830a53d8538198ded`; the new tests remain **exact-head CI pending** until all three jobs pass on `eb0145e...`.


### Final exact-head guest A0 verification — PASS

The expanded Chat 03 × Chat 06 integration candidate is now green on its exact current head:

- PR #100 head: `eb0145ed2f35bd2ee91b5eb3d299a358edb75879` (base remains Chat 00 PR #75 head `71ffe21b584a4f50512a268fbab5312e2a442dd3`).
- PR workflow run `49705618994`: `landing-integration` PASS, `frontend-build` PASS, `backend-tests` PASS.
- Backend job completed the full backend suite, SQLite migration suite, and PostgreSQL migration integration suite successfully. The new guest-specific tests prove real application-root guest resolver → Landing identity route behavior, A0 policy projection, immediate revocation denial, and fresh-install guest schema constraints/isolation.
- The previous Growth goal browser smoke failure was transient: frontend retry passed on the same parent candidate SHA, and the expanded latest-head run passed frontend browser acceptance and production build without a retry.

**Updated guest blocker status:** implementation + exact-head CI = PASS for the identity-only/A0 scope. Remaining is Chat 00 owner review/acceptance of the candidate-only composition-root router registration and final master integration acceptance. This does **not** enable guest task execution, model access, tools, agents, uploads, or integrations; those remain explicitly disabled by A0 policy and are not claimed as complete. PR #100 remains open/draft/unmerged.


## 2026-12-16 — latest integration execution audit (issue #101)

**Decision remains BLOCKED / NOT ACCEPTED / NOT RELEASE-READY.** The previous sections record earlier snapshots; the following is the latest direct code/PR inspection.

### Current draft candidates and exact-head CI

| Candidate | Exact head | Workflow run | Result | What it proves |
|---|---|---:|---|---|
| Chat 00 composition PR #75 | `71ffe21b584a4f50512a268fbab5312e2a442dd3` | #49694271133 | 3/3 pass | Composition CI for the Chat 00-owned base |
| Chat 02 shell PR #98 | `54dfc2683d20c08050ba720c838de4574fb380e0` | #49700270330 | 3/3 pass | Public shell candidate on Chat 00 base; it still does not mount Chat 05's actual CapabilityExplorer |
| Chat 03 × Chat 06 PR #100 | `eb0145ed2f35bd2ee91b5eb3d299a358edb75879` | #49705618994 | 3/3 pass | Guest A0 identity-only integration and migration/worker isolation tests |
| Chat 03 producer PR #44 | `ac3a21aa642c1f9a68344d3a80f2a86758ff1922` | #49701730498 | 2/2 pass | Producer backend/frontend CI |
| Chat 05 PR #54 | `8df9d336874f84dc90e09d0a941dfd5379e5bcfa` | #49568428594 | 2/2 pass | Explorer component/adapter implementation CI only |
| Chat 04 PR #92 | `e402dc83684d5ad802f4ac56d2dac7888a5d188b` | #49580248021 | 2/2 pass | Voice implementation CI only |
| Chat 01 PR #95 | `35cb320e301a02996379858410833f18f51516c7` | #49578127192 | 3/3 pass | Renderer QA increment CI only |
| Chat 07 PR #97 | `33e24afd4df946e38e2b6abcb8550bc74a20dcee` | #49696263807 | 3/3 pass | Current-lineage composition/conformance candidate CI only |

These candidates are separate trees and are not a unified release candidate. Passing isolated runs must not be added together and described as a single integrated pass.

### Newly verified blockers

1. **Canonical capability registry is not concretely bound.** The synchronized WS-03 module `backend/app/landing/orchestration/capabilities.py` contains protocols and a fail-closed `LandingCapabilityService`, but no concrete registry, policy, one-time plan-bound approval consumer or executor is injected. The current `GET /api/v1/landing/capabilities` handler returns an empty `items` list. The current `backend/app/agent_runtime.py` specialist `TOOL_PERMISSIONS`/ `_execute` is not by itself a safe Landing capability registry: the inspected legacy resource/memory search helpers do not apply principal ownership filters, and specialist allowlists are not principal-specific policy. Do not wire these handlers directly into Landing execution.
2. **Actual Chat 05 explorer is not mounted in the public Landing shell.** Chat 02's PR #98 `LandingExperience` still renders static capability-area links. Chat 05's PR #54 supplies `CapabilityExplorer` and its presentation adapter, but the public route is unauthenticated while the existing Landing capability endpoint uses the authenticated dependency and returns no descriptors. The product must decide whether this is an authenticated workspace surface or a reviewed public A0 surface before transport wiring; frontend metadata must not grant guest access.
3. **Voice/avatar bridge lacks a safe single-playback owner.** Chat 01's renderer consumes `companion-speech.v1` and `companion-interrupt.v1`; the legacy Character Studio flow already dispatches `companion-speak` with an audio URL and viseme metadata. Chat 04's `createCharacterSpeechOutput` also owns audio playback and exposes metadata callbacks. Simply forwarding those callbacks into a second renderer speak event would start duplicate audio. A versioned bridge must define one audio owner, shared playback clock, cumulative chunk offsets, cancellation, error and cleanup semantics before wiring.
4. **No single synchronized candidate exists.** PR #98 and PR #100 are distinct draft candidates on the Chat 00 base. Chat 01/04 implementation branches and dependencies are not composed into either candidate. PR #97's green CI is a separate conformance candidate, not evidence that all eight workstreams share one SHA.

### Tracking and next acceptance sequence

GitHub issue [#101 — Master integration blockers](https://github.com/DHRITII-AS11/companion-os/issues/101) records owners, code evidence, required implementation and acceptance tests for these four blocking areas.

Required order:
1. Chat 00 defines/binds the canonical registry and principal-specific policy source; Chat 03 integrates the transactional approval/executor seam; Chat 05 consumes the actor-filtered projection. Keep guest A0 identity-only.
2. Chat 02 and Chat 05 agree the explorer route/audience and mount the real component using the correct authenticated or explicitly approved guest transport.
3. Chat 01 and Chat 04 define and implement the single-owner playback/viseme bridge in authenticated Character Studio; Chat 07 adds real combined browser coverage.
4. Reconcile Chats 00–07 onto one owner-reviewed candidate, then run all required CI and conformance on that exact SHA. Complete the release-evidence manifest only after every mandatory gate and human/device sign-off is available.

**No merge, approval, production guest enablement, deployment or release authorization is granted.**
