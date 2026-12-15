# WS-07 Phase 4 — Cross-Workstream Composition and E2E

**Status: IN PROGRESS — Wave A composition coverage expanded; Waves B–E remain integration-blocked.**  
**Base:** Chat 00 PR #69 head `c61e87b832c79e5fd54131fb871b58bba4a3557e`.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**` only.  
**Contract baseline:** Landing v1.0.0; no schema change is introduced.

## Objective

Move from isolated producer-interface integration (Phase 3) to cross-workstream tests through the actual application composition and, as dependencies become available, the real Landing browser experience. Do not substitute a test-only application mount for the central composition root, duplicate producer implementations, or infer acceptance from a green mock.

## Phase 4 execution waves

| Wave | Scope | Required producer dependency | Status |
|---|---|---|---|
| A | Real application composition: central router registration, principal authentication, guest fail-closed behavior, cross-principal isolation, task admission/idempotency, execution denial, event replay, empty capability projection and approval fail-closed behavior | Chat 00 composition PR #69 + Chat 03 router | **Expanded — test authored; execution pending** |
| B | Guest-to-Landing actor/session boundary and guest A0 restrictions | Chat 06 trusted actor resolver integrated by Chat 00; current PR #69 explicitly keeps Landing principal-only | Blocked on producer integration; continue other waves |
| C | Real Landing browser flow: shell, task state, stream/reconnect, responsive/accessibility and existing workspace regression | Chat 02 stable public route and Chat 00 central route composition | Pending stable combined frontend candidate |
| D | Capability discovery through trusted server metadata, with UI visibility never treated as execution permission | Chat 05 projection + Chat 03 canonical registry/policy endpoint | Pending shared endpoint/registry binding |
| E | Companion/voice presentation integration: real task/voice state projection, expression/viseme event compatibility, reduced motion and fallback | Chat 01 renderer/asset adapter + Chat 02 stage + Chat 04 speech events | Partial producer slices; full composition pending |

## Implemented in this increment

### Wave A — actual central application composition

Added and expanded `tests/landing/integration/test_ws00_composition.py`:
- Uses the real `app.main:app` composition root from Chat 00 PR #69, not a test-only FastAPI instance.
- Confirms the Landing session, conversation and task routes are registered on the application.
- Confirms unauthenticated Landing access returns 401.
- Confirms a `Guest` authorization scheme is not silently promoted to a principal; it returns 401 while the Landing actor bridge remains intentionally principal-only.
- Creates a real principal token and exercises the mounted session/conversation endpoints.
- Confirms a second principal cannot read the first principal's conversation (404 non-disclosure).
- Confirms authenticated callers cannot request `execute_allowed` (409 fail-closed).
- Confirms the composed capability endpoint exposes an empty catalogue while trusted registry wiring is absent.
- Confirms approval attempts fail closed (409) while no approval issuer is configured.
- Exercises real informational task admission, same-key/same-body idempotent replay, same-key/different-body 409 conflict, owner task retrieval, cross-principal task/cancel/events/approval 404 non-disclosure, task cancellation, and authenticated SSE accepted/cancelled event replay with strictly increasing sequence IDs.
- Stubs only the background model worker in this composition test to avoid provider/network dependencies; auth, route handlers, persistence, policy denials and SSE remain real. Worker lifecycle is separately exercised by the Phase 3 producer-boundary suite.
- Cleans up the test-owned principal identities and Landing resources.

Added `tests/landing/run_phase4_composition.sh` as a repeatable focused runner.

## Integration constraints verified from producer branches

- Chat 00 PR #69 is a one-file composition-root integration based on Chat 03 PR #44. It registers the Landing router and startup recovery hook; it explicitly keeps Landing principal-only until Chat 06's trusted guest actor resolver is integrated.
- Chat 06 guest lifecycle/data routes exist in separate PR ancestry (#55 → #59); they are not yet the Landing actor resolver and are not assumed to grant Landing access.
- Chat 05 PR #54 provides capability-card projection, but its description says the shared Landing runtime capability endpoint/response envelope is not yet available for live HTTP wiring.
- Chat 02's hero branch (#42) is a separate stacked frontend lineage; a merged real application/browser candidate is not yet established.
- Chat 01 renderer/rig/facial-expression branches remain independently stacked; browser/device acceptance is not inferred from isolated Blender or Playwright producer tests.

## Verification

- The Wave A test and runner are authored. The test stubs only the background model worker for deterministic HTTP composition coverage; security dependencies, API handlers, database persistence and event stream remain real.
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

The Chat 00 composition candidate (PR #69) mounts the WS-03 Landing router on the real application. The same candidate still carries a WS-03 backend test named `test_landing_router_is_not_registered_until_central_composition_approval` whose stated assertion expects `GET /api/v1/landing/capabilities` to return 404. That expectation is incompatible with the composition change. WS-07 reported this to Chat 00 on PR #69 (comment ID 7727936266) and requested that the producer-owned test be reconciled by WS-03/Chat 00. WS-07 did not modify producer-owned backend tests or composition code.

### Current dependency re-check

- Chat 06 PR #59 still implements guest-trial lifecycle/data isolation, not the trusted guest-to-Landing actor resolver required by Wave B. Landing guest access therefore remains correctly fail-closed.
- Chat 05 PR #54 supplies frontend capability normalization/projection and a frontend E2E test, but no integrated trusted Landing capability endpoint/registry binding was evidenced in its changed-file set. Wave D cannot be tested end-to-end without the canonical producer endpoint and policy binding.
- Chat 02 PR #42 remains a separate hero integration branch; it does not establish the stable, integrated Landing application flow required by Wave C.
- Chat 01 PR #63 and Chat 04 PR #47 remain separate producer branches; their work does not establish a composed Landing stage/voice event path for Wave E.
- PR #67 exact head `7854cbf574730f75d0ef3d361e4366a4e07e7abe` has no associated GitHub Actions `pull_request` workflow runs at this check. The Phase 4 runner has not been executed in a full checkout in this environment.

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

- Chat 00 PR #69 is **closed without being merged** (GitHub reports `merged=false`). Its composition commit is therefore not established as an accepted shared integration base. PR #67 remains based on its exact branch head for review only.
- Chat 06 PR #55/#59 still describe guest trial lifecycle/data isolation; their stated scope excludes guest-to-Landing actor resolution and enabling guest access to AI/domain capabilities. Wave B remains blocked.
- Chat 02 PR #40 establishes the public landing application architecture and PR #42 adds the hero/Companion stage, but both remain open/unmerged and on their own stacked frontend lineage. No combined backend+frontend application candidate was found for Wave C.
- Chat 05 PR #54 provides frontend capability metadata projection, while Chat 03 PR #44 exposes a fail-closed/empty capability seam. A trusted, live registry-to-Landing endpoint integration was not found; Wave D remains blocked.
- Chat 01 PR #63 and Chat 04 PR #47 remain separate producer implementations. No combined route-to-stage-to-renderer-to-speech E2E application was found; Wave E remains blocked.
- PR #67's latest implementation commit has no associated GitHub Actions `pull_request` run at this check. Exact-head test execution remains pending.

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

The Phase 4 candidate remains based on the earlier Chat 00 PR #69 composition branch. Chat 00 has since published PR #69 against a newer WS-03 producer head; the branch histories are divergent (the compare reports 7 commits behind and 12 ahead), so WS-07 has not blindly retargeted the Phase 4 PR. A safe rebase/integration base must be published by Chat 00 or explicitly coordinated across the owners before the E2E suite can be considered tested against the current composition candidate.


## Current composition candidate port — 2026-12-15

The Phase 4 test suite has been ported onto a fresh WS-07 branch based directly on Chat 00 PR #69 head `c61e87b832c79e5fd54131fb871b58bba4a3557e`. This avoids the divergent-history problem of the superseded PR #61 base; the new branch contains only WS-07-owned `tests/landing/**` files atop the current composition candidate.

PR #69's own backend CI run `49494324988` completed with failure. Its PR description identifies the known stale WS-03 pre-composition assertion that still expects the registered Landing capabilities route to return 404. WS-03 owns that test and must reconcile it with the now-mounted router while preserving authentication/authorization coverage. The WS-07 Phase 4 root test path is also not included in the current shared CI workflow's path filters or backend pytest invocation; the focused runner remains the explicit test command until Chat 00 integrates it into CI. No test pass is claimed.
