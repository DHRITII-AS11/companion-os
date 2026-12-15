# WS-07 Phase 4 — Cross-Workstream Composition and E2E

**Status: IN PROGRESS — Wave A composition coverage expanded; Waves B–E remain integration-blocked.**  
**Base:** Chat 00 PR #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**` only.  
**Contract baseline:** Landing v1.0.0; no schema change is introduced.

## Objective

Move from isolated producer-interface integration (Phase 3) to cross-workstream tests through the actual application composition and, as dependencies become available, the real Landing browser experience. Do not substitute a test-only application mount for the central composition root, duplicate producer implementations, or infer acceptance from a green mock.

## Phase 4 execution waves

| Wave | Scope | Required producer dependency | Status |
|---|---|---|---|
| A | Real application composition: central router registration, principal authentication, guest fail-closed behavior, cross-principal isolation, task admission/idempotency, execution denial, event replay, empty capability projection and approval fail-closed behavior | Chat 00 composition PR #75 + Chat 03 router | **Expanded — test authored; execution pending** |
| B | Guest-to-Landing actor/session boundary and guest A0 restrictions | Chat 06 trusted actor resolver integrated by Chat 00; current PR #75 explicitly keeps Landing principal-only | Blocked on producer integration; continue other waves |
| C | Real Landing browser flow: shell, task state, stream/reconnect, responsive/accessibility and existing workspace regression | Chat 02 stable public route and Chat 00 central route composition | Pending stable combined frontend candidate |
| D | Capability discovery through trusted server metadata, with UI visibility never treated as execution permission | Chat 05 projection + Chat 03 canonical registry/policy endpoint | Pending shared endpoint/registry binding |
| E | Companion/voice presentation integration: real task/voice state projection, expression/viseme event compatibility, reduced motion and fallback | Chat 01 renderer/asset adapter + Chat 02 stage + Chat 04 speech events | Partial producer slices; full composition pending |

## Implemented in this increment

### Wave A — actual central application composition

Added and expanded `tests/landing/integration/test_ws00_composition.py`:
- Uses the real `app.main:app` composition root from Chat 00 PR #75, not a test-only FastAPI instance.
- Confirms the Landing session, conversation and task routes are registered on the application.
- Confirms unauthenticated Landing access returns 401.
- Confirms malformed `Guest` tokens, JWT-shaped guest credentials and guest-session-like Bearer credentials are not promoted to principals; all return 401 while the Landing actor bridge remains intentionally principal-only.
- Creates a real principal token and exercises the mounted session/conversation endpoints.
- Confirms a second principal cannot read the first principal's conversation (404 non-disclosure).
- Confirms authenticated callers cannot request `execute_allowed` (409 fail-closed).
- Confirms the composed capability endpoint exposes an empty catalogue while trusted registry wiring is absent.
- Confirms approval attempts fail closed (409) while no approval issuer is configured.
- Exercises real informational task admission, missing/malformed Idempotency-Key rejection (422), same-key/same-body idempotent replay, same-key/different-body 409 conflict, owner task retrieval, cross-principal task/cancel/events/approval 404 non-disclosure, task cancellation, and authenticated SSE accepted/cancelled event replay with strictly increasing sequence IDs.
- Stubs only the background model worker in this composition test to avoid provider/network dependencies; auth, route handlers, persistence, policy denials and SSE remain real. Worker lifecycle is separately exercised by the Phase 3 producer-boundary suite.
- Cleans up the test-owned principal identities and Landing resources.

Added `tests/landing/run_phase4_composition.sh` as a repeatable focused runner.

## Integration constraints verified from producer branches

- Chat 00 PR #75 is a one-file composition-root integration based on Chat 03's Phase 4 producer candidate. It registers the Landing router and startup recovery hook; it explicitly keeps Landing principal-only until Chat 06's trusted guest actor resolver is integrated.
- Chat 06 guest lifecycle/data routes exist in separate PR ancestry (#55 → #59); they are not yet the Landing actor resolver and are not assumed to grant Landing access.
- Chat 05 PR #54 provides capability-card projection, but its description says the shared Landing runtime capability endpoint/response envelope is not yet available for live HTTP wiring.
- Chat 02's hero branch (#42) is a separate stacked frontend lineage; a merged real application/browser candidate is not yet established.
- Chat 01 renderer/rig/facial-expression branches remain independently stacked; browser/device acceptance is not inferred from isolated Blender or Playwright producer tests.

## Verification

- The Wave A test and runner are authored. The test stubs only the background model worker for deterministic HTTP composition coverage; security dependencies, API handlers, database persistence and event stream remain real. A separate lifespan test also exercises Chat 00's startup recovery callback handoff into the event loop without performing external model work.
- **Not executed in a full checkout.** No passing test count or CI result is claimed.
- The exact Chat 00 base commit has not supplied a passing WS-07 Phase 4 run; the new PR must be validated on its exact head.
- Existing backend CI discovery for root `tests/landing/**` remains a known gap; the focused runner is provided pending Chat 00 shared CI integration.
- No production files, shared schemas, central route, CI workflow, identity implementation, capability registry, renderer or voice implementation are changed.

## Exit criteria

- [ ] Wave A exact-head backend integration tests pass on the final Chat 00 composition candidate.
- [ ] Wave B guest actor bridge is available and guest A0/expiry/revocation/non-disclosure tests pass through the actual Landing routes.
- [ ] Wave C real browser flow runs against the integrated frontend/backend candidate, including reconnect/replay and existing workspace regression.
- [ ] Wave D trusted capability metadata is exercised through the actual endpoint; no frontend authorization is inferred.
- [ ] Wave E companion/voice state is verified through the real UI/renderer adapters, with accessibility/reduced-motion/fallback coverage.
- [ ] Exact integrated SHA, test commands, workflow run IDs and any unsupported device/manual gates are recorded.
- [ ] No unexplained skips, mocked security enforcement, or ownership-boundary violations remain.

**Phase 4 remains IN PROGRESS.** This initial commit establishes the real-composition test slice; it does not claim cross-workstream E2E completion, technical acceptance, approval, merge or release readiness.


## Additional integration findings — 2026-12-15

### Wave A compatibility defect

The Chat 00 composition candidate (PR #75) mounts the WS-03 Landing router on the real application. The same candidate still carries a WS-03 backend test named `test_landing_router_is_not_registered_until_central_composition_approval` whose stated assertion expects `GET /api/v1/landing/capabilities` to return 404. That expectation is incompatible with the composition change. WS-07 previously reported this mismatch to Chat 00 on the earlier PR #61 candidate (comment ID 7727936266). The same stale producer assertion is still present in the newer PR #75 candidate, whose description records it as a known CI blocker. WS-07 does not modify producer-owned backend tests or composition code.

### Current dependency re-check

- Chat 06 PR #59 still implements guest-trial lifecycle/data isolation, not the trusted guest-to-Landing actor resolver required by Wave B. Landing guest access therefore remains correctly fail-closed.
- Chat 05 PR #54 supplies frontend capability normalization/projection and a frontend E2E test, but no integrated trusted Landing capability endpoint/registry binding was evidenced in its changed-file set. Wave D cannot be tested end-to-end without the canonical producer endpoint and policy binding.
- Chat 02 PR #42 remains a separate hero integration branch; it does not establish the stable, integrated Landing application flow required by Wave C.
- Chat 01 PR #63 and Chat 04 PR #47 remain separate producer branches; their work does not establish a composed Landing stage/voice event path for Wave E.
- PR #74 exact head `7854cbf574730f75d0ef3d361e4366a4e07e7abe` has no associated GitHub Actions `pull_request` workflow runs at this check. The Phase 4 runner has not been executed in a full checkout in this environment.

## Phase 4 disposition

**Implementation remains incomplete and blocked by cross-workstream producer integration.** Wave A's initial test slice is authored, but exact-head execution and the stale producer-test expectation must be resolved. Waves B–E cannot be truthfully marked complete until the interfaces listed above are integrated. No production implementation was duplicated or bypassed, and no approval, merge, or release action was taken.


## Latest implementation pass — 2026-12-15

### Wave A expansion

The real-composition test now covers more than route registration and conversation isolation. It also exercises the mounted task API for:

- fail-closed rejection of `execute_allowed`;
- informational `suggest_only` task admission;
- same-key/same-body idempotency replay;
- owner task retrieval and cross-principal task 404 non-disclosure;
- authenticated SSE event retrieval and strictly increasing event sequence IDs.

These assertions are authored against the actual `app.main:app` and real persistence path. They have **not** been executed in a full checkout; no pass count is claimed.

### Dependency state rechecked

- Chat 00 PR #75 remains open/draft and unmerged; GitHub currently reports `mergeable=false`. Its exact-head backend CI run `49497126997` failed (5 failed, 393 passed, 4 skipped); frontend build passed. The failures are producer-side WS-03 orchestration/recovery expectations plus the obsolete pre-composition route assertion. PR #77 is based on its exact head as a test candidate, not an accepted shared integration base.
- Chat 06 PR #55/#59 still describe guest trial lifecycle/data isolation; their stated scope excludes guest-to-Landing actor resolution and enabling guest access to AI/domain capabilities. Wave B remains blocked.
- Chat 02 PR #40 establishes the public landing application architecture and PR #42 adds the hero/Companion stage, but both remain open/unmerged and on their own stacked frontend lineage. No combined backend+frontend application candidate was found for Wave C.
- Chat 05 PR #54 provides frontend capability metadata projection, while Chat 03 PR #44 exposes a fail-closed/empty capability seam. A trusted, live registry-to-Landing endpoint integration was not found; Wave D remains blocked.
- Chat 01 PR #63 and Chat 04 PR #47 remain separate producer implementations. No combined route-to-stage-to-renderer-to-speech E2E application was found; Wave E remains blocked.
- The superseded PR #74 had no associated GitHub Actions `pull_request` run. Current PR #77 also has no exact-head run because the shared workflow does not trigger on root `tests/landing/**` changes. Exact-head execution of WS-07's focused runner remains pending.

### Phase 4 disposition

Wave A implementation coverage is now materially broader, but Phase 4's defined cross-workstream E2E exit criteria are not met. Waves B–E require producer-owned integration work; WS-07 must not fabricate a guest actor bridge, registry endpoint, public application composition, or renderer/voice pipeline inside test code. **Phase 4 remains IN PROGRESS.** No merge, approval, or release was performed.


### Wave A security-surface extension

The composed application test additionally asserts that:

- `GET /api/v1/landing/capabilities` returns an empty `items` list while no trusted capability registry is wired;
- an approval attempt against a real admitted task returns 409 while no approval issuer is configured.

This covers the current fail-closed behavior at the real HTTP boundary; it does **not** count as implementation of a live capability registry or approval service.


## Deterministic composition test refinement — 2026-12-15

The Wave A test now replaces only the background model worker with a no-op, then explicitly cancels the admitted task before reading its SSE stream. This avoids external model/provider calls and prevents a non-terminal stream from waiting for its 55-second timeout. The test still traverses the real central FastAPI application, principal-token dependency, WS-03 route handlers, database persistence, policy denial paths, task cancellation, and SSE generator. No auth or authorization enforcement is mocked.

The capability empty-catalogue and approval-issuer fail-closed assertions are included in the same real-composition test. These are conformance assertions for current safe behavior, not a claim that a live registry or approval issuer has been implemented.


## Additional composed authorization coverage — 2026-12-15

The Wave A HTTP test now also attempts to reuse an idempotency key with a different request body (expected 409), and attempts task cancellation, event-stream access, and approval access as a second principal (expected 404 for each). This strengthens the actual composition-root test beyond read-only cross-principal isolation. The same-owner task is then cancelled and its accepted/cancelled events are checked through the real SSE route.

The superseded PR #67 was based on the earlier PR #61 branch and was closed after the suite was ported. PR #74 then moved the tests to the PR #69 candidate. The current PR #77 is based directly on Chat 00 PR #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`; no blind retarget or merge of divergent histories was performed.


## Current composition candidate port — 2026-12-15

The Phase 4 test suite has been ported onto a fresh WS-07 branch based directly on Chat 00 PR #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`. This avoids the divergent-history problem of the superseded PR #61 base; the new branch contains only WS-07-owned `tests/landing/**` files atop the current composition candidate.

PR #75's own backend CI run `49497126997` completed with failure: 5 failed, 393 passed, 4 skipped; frontend build passed. Failures are `test_a2_requires_exact_plan_bound_approval`, `test_missing_approval_blocks_step_and_skips_dependents`, `test_a3_requires_step_up_and_a4_is_always_denied`, `test_landing_router_is_not_registered_until_central_composition_approval`, and `test_recovery_resumes_persisted_accepted_tasks_and_skips_fresh_planning`. These are WS-03-owned tests/producer behavior; WS-07 does not change them. The WS-07 Phase 4 root test path is also not included in the current shared CI workflow's path filters or backend pytest invocation; the focused runner remains the explicit test command until Chat 00 integrates it into CI. No test pass is claimed.


## Current Chat 00 composition v4 port — 2026-12-15

The Phase 4 suite has been ported onto a fresh WS-07 branch based directly on Chat 00 PR #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`. This supersedes the PR #74 test candidate based on closed Chat 00 PR #69. The new branch contains only WS-07-owned `tests/landing/**` files atop the current composition v4 candidate.

### Additional Wave A implementation

Added a second real-app lifespan test that replaces the recovery worker boundary with a deterministic callback, then verifies the callback supplied by Chat 00's actual lifespan is handed off through `call_soon_threadsafe` and `asyncio.to_thread`. It verifies the owner/task identifiers arrive at the worker callback without making a provider call or mutating unrelated application state.

### New producer interface availability

- Chat 00 PR #75 now composes the latest advertised WS-03 Phase 4 gateway head and registers startup recovery. Landing remains principal-only; Wave B is still gated on Chat 06's trusted actor resolver.
- Chat 06 PR #73 adds registered-principal public registration/login/password recovery, but its stated scope does not implement guest-to-Landing actor resolution. It is not treated as satisfying Wave B.
- Chat 01 PR #76 adds authoritative renderer state projection and sequence-gap reconciliation on top of its renderer stack. It is not yet composed with Chat 02's Landing stage and Chat 04's speech runtime in a single application candidate; Wave E remains partially available but not end-to-end.
- Chat 00's PR #75 exact-head CI is the current backend composition verification source. WS-07's root `tests/landing/**` suite is still omitted from the shared CI workflow trigger and pytest invocation, so the focused runner remains necessary until the CI owner integrates it.

No approval, merge, or release action is performed.


### Current composition candidate and producer CI — refreshed

Chat 00 PR #75 is still open/draft and currently non-mergeable. Its exact-head backend run `49497126997` completed with 5 failures, 393 passes and 4 skips; frontend build succeeded. The failures are all in WS-03-owned tests: three agent approval/step-up expectations, one obsolete pre-composition router-absence expectation, and one recovery fairness expectation. WS-07 does not edit those producer-owned tests.

The new WS-07 branch adds one more composition-root check: Chat 00's lifespan supplies a recovery callback, and the callback is handed off to the event loop and worker thread with the correct actor/task identifiers. This verifies the composition handoff without asserting the producer recovery algorithm itself.


## Wave C frontend browser slice — 2026-12-15

Added a separate test-only contribution on the Chat 02 public Landing + hero candidate (PR #42):

- WS-07 PR #79 adds browser checks for keyboard-first skip-link behavior, semantic landmarks/heading structure, valid in-page section links, 390px mobile horizontal-overflow detection, single-column capability-card stacking, and preserved workspace destinations.
- The tests live under `frontend/tests/landing/**`, WS-07's owned frontend test path. They do not change Chat 02 components/styles or Chat 01 renderer code.
- Exact-head workflow run `49498490678` was created for the PR #79 frontend path and was still in progress at this status update.
- This advances frontend-only Wave C conformance. It does not close Wave C: the real browser suite is based on Chat 02's PR #42 branch and is not yet running against the Chat 00 composed backend candidate in one integrated branch.


### Latest Wave A security-boundary extension

The composition test now also sends three guest-shaped authorization values (including JWT-shaped and Bearer guest-session-like values) and expects 401 for each. Task admission also verifies missing and malformed `Idempotency-Key` values return 422 before testing valid replay and conflict behavior.


## Wave C verification refresh and implementation extension — 2026-12-15

- The separate public Landing browser conformance PR #79 exact-head workflow run 49498490678 completed successfully on head 472cc3dde99e07595e3026cae631accca6a495d5. Both frontend-build and backend-tests jobs concluded success; the browser acceptance/accessibility step and frontend production build completed successfully.
- This is a green CI result for the then-current PR #79 head only. It does not execute the root tests/landing/** Phase 4 backend runner, and it does not establish a combined backend/frontend application candidate.
- Wave C browser coverage is extended in a follow-up commit to test live prefers-reduced-motion changes (animated renderer → static accessible presentation → animated renderer) and the Landing stage's eager-render fallback when IntersectionObserver is unavailable.
- These assertions exercise the actual Chat 02 LandingCompanionStage adapter on the existing public Landing branch. They do not alter producer code or duplicate the WS-01 renderer.
- The follow-up commit requires a new exact-head CI run; the earlier successful run is not evidence for the new head.
- Wave C therefore remains partial: the public Landing browser slice has passed once, but the full integrated browser flow, task state/stream reconnect, and combined backend/frontend candidate remain outstanding.


## Final dependency and exact-head refresh — 2026-12-15

### Wave C browser run correction

- The first CI run after adding the IntersectionObserver fallback test (run 49500702676) executed 41 browser tests successfully and failed only the new fallback test. Root cause: the test defined `window.IntersectionObserver` with value `undefined`, which leaves the property present; the producer adapter checks property presence and then attempts construction. This did not simulate an unavailable browser API.
- Corrected the test to remove the property with `Reflect.deleteProperty(window, "IntersectionObserver")` on WS-07's test branch. Follow-up exact-head run 49502041367 is in progress on commit 123d0d03792e86dc6eeb37767f56e390d3fa6deb. No result is claimed until it completes.

### Producer integration refresh

- Chat 03 PR #44 has advanced to head `c1ba46aaeb70ca16ea0a5439385f65accb54ac33`, adding Phase 4 agent orchestration, Phase 5 tool/MCP adapter boundaries and Phase 6 presentation/public-event projection. These remain injected/fail-closed interfaces pending canonical runtime/registry/policy/approval bindings.
- Chat 00 PR #75 still composes the older Chat 03 head `4a41b9cb5f54316c7ee21cd0b3ad015d2e867f3b`; its base is behind current Chat 03 PR #44. Its exact-head backend run 49497126997 remains failed (5 producer-owned failures, 393 passes, 4 skips). WS-07 cannot advance the composed backend tests to the newer producer implementation until Chat 00 publishes an updated composition candidate.
- Chat 06 PR #73 is public principal registration/authentication only. PR #59 remains guest-trial data isolation. Neither changed-file set contains a trusted guest-to-Landing actor resolver or composition wiring; Wave B remains blocked.
- Chat 05 PR #54 remains frontend capability projection/normalization and design work. It does not supply the trusted server registry/policy endpoint needed to exercise live capability discovery through Landing; Wave D remains blocked.
- Chat 04 PR #47 supplies speech recognition/output/conversation adapters. Chat 01 PR #76 supplies authoritative renderer state projection; PR #70 supplies viseme timeline; PR #72 supplies renderer updates. These are separate producer branches and are not wired through Chat 02's Landing stage in one application candidate; Wave E remains blocked at the cross-workstream composition boundary.
- Chat 02 PR #42 remains the separate public Landing + Companion hero frontend branch. PR #79 validates that frontend candidate; it is not a combined Chat 00 backend + Chat 02 frontend branch.

### Phase 4 disposition

WS-07 has implemented the independently testable composition and browser conformance slices within its owned test paths. Phase 4 cannot truthfully be marked complete: Wave A is based on a stale Chat 00 composition candidate with producer CI failures; Wave B requires the guest actor bridge; Wave C lacks a combined backend/frontend candidate and is awaiting corrected exact-head CI; Wave D lacks trusted live registry/policy wiring; Wave E lacks the composed renderer/voice state path. These are implementation dependencies, not approval tasks. No producer code, shared CI workflow, or other workstream-owned paths are modified by WS-07.


## Exact-head Wave C verification — 2026-12-15 (latest)

- PR #79 head `123d0d03792e86dc6eeb37767f56e390d3fa6deb` completed workflow run `49502041367` successfully.
- Both `frontend-build` and `backend-tests` jobs concluded `success`.
- The frontend job completed the browser acceptance/accessibility step and production frontend build successfully. This verifies the corrected IntersectionObserver-unavailable test on the exact PR #79 head.
- The backend job completed its configured backend tests, SQLite migration suite, Docker sandbox isolation, OCR checks and PostgreSQL migration integration suite successfully.
- This run does **not** execute `tests/landing/**` or the Wave A focused composition runner; the shared CI discovery gap remains. It also does not combine PR #79's Chat 02 frontend base with Chat 00's backend composition.
- PR #75 remains a separate, stale composition candidate based on WS-03 head `4a41b9cb5f54316c7ee21cd0b3ad015d2e867f3b`, while WS-03 PR #44 is now at `c1ba46aaeb70ca16ea0a5439385f65accb54ac33`. The prior PR #75 backend run `49497126997` had 5 producer-owned failures (393 passed, 4 skipped). No WS-03 or Chat 00-owned files were changed by this update.

**Updated disposition:** Wave C's separate frontend browser conformance slice is now implemented and green on its exact head. Phase 4 remains **IN PROGRESS** because Wave A's focused suite has not been executed against a current passing Chat 00 composition candidate, Wave B guest actor resolution is absent, Wave C still lacks combined backend/frontend task-stream E2E, Wave D lacks trusted live registry/policy wiring, and Wave E lacks the composed renderer/voice event path.


## Wave E renderer/card integration increment — 2026-12-15

- Added WS-07 PR #82 on a dedicated test branch based on Chat 01 PR #81's Phase 9 renderer head `d999b4e3a43ea8c5e769ddefaf98895dca3189a0`.
- PR #82 adds browser conformance for the actual Companion3D renderer's semantic capability-card DOM adapter: pointer hover/exit, keyboard focus/blur, Explore selection, invalid/unavailable card rejection, task-state priority, voice-activity priority and reduced-motion suppression.
- The browser fixture uses the documented card DOM shape rather than mounting Chat 05's React CapabilityExplorer. This intentionally tests the real renderer adapter without duplicating Chat 05 UI; actual React-card-to-public-Landing mounting remains unverified.
- Exact-head PR workflow run `49503875405` was created for PR #82 and is currently in progress. The companion GLB and backend jobs have started; no test result is claimed.
- PR #82 changes only `frontend/tests/e2e/**` and `tests/landing/**`. It does not alter WS-01, WS-02, WS-03, WS-04, WS-05, WS-06, Chat 00 composition, or shared CI production paths.

### Updated Wave E disposition

Renderer/card adapter integration coverage is now authored. Full Wave E remains incomplete until a combined application candidate mounts Chat 05's real CapabilityExplorer in Chat 02's public Landing, consumes Chat 03 authoritative task/voice presentation events through Chat 00 composition, and connects Chat 04's verified speech lifecycle to the same Companion3D instance. Task → state → renderer/viseme → voice lifecycle and reconnect/cancellation E2E remain outstanding.
