# WS-07 Phase 4 — Cross-Workstream Composition and E2E

**Status: IN PROGRESS — first real-application composition slice implemented.**  
**Base:** Chat 00 PR #61 head `4b757d06061aed68bbc1f5774cc6392a102da14c`.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**` only.  
**Contract baseline:** Landing v1.0.0; no schema change is introduced.

## Objective

Move from isolated producer-interface integration (Phase 3) to cross-workstream tests through the actual application composition and, as dependencies become available, the real Landing browser experience. Do not substitute a test-only application mount for the central composition root, duplicate producer implementations, or infer acceptance from a green mock.

## Phase 4 execution waves

| Wave | Scope | Required producer dependency | Status |
|---|---|---|---|
| A | Real application composition: central router registration, principal authentication, guest fail-closed behavior and cross-principal conversation isolation | Chat 00 composition PR #61 + Chat 03 router | **Started — test authored** |
| B | Guest-to-Landing actor/session boundary and guest A0 restrictions | Chat 06 trusted actor resolver integrated by Chat 00; current PR #61 explicitly keeps Landing principal-only | Blocked on producer integration; continue other waves |
| C | Real Landing browser flow: shell, task state, stream/reconnect, responsive/accessibility and existing workspace regression | Chat 02 stable public route and Chat 00 central route composition | Pending stable combined frontend candidate |
| D | Capability discovery through trusted server metadata, with UI visibility never treated as execution permission | Chat 05 projection + Chat 03 canonical registry/policy endpoint | Pending shared endpoint/registry binding |
| E | Companion/voice presentation integration: real task/voice state projection, expression/viseme event compatibility, reduced motion and fallback | Chat 01 renderer/asset adapter + Chat 02 stage + Chat 04 speech events | Partial producer slices; full composition pending |

## Implemented in this increment

### Wave A — actual central application composition

Added `tests/landing/integration/test_ws00_composition.py`:
- Uses the real `app.main:app` composition root from Chat 00 PR #61, not a test-only FastAPI instance.
- Confirms the Landing session, conversation and task routes are registered on the application.
- Confirms unauthenticated Landing access returns 401.
- Confirms a `Guest` authorization scheme is not silently promoted to a principal; it returns 401 while the Landing actor bridge remains intentionally principal-only.
- Creates a real principal token and exercises the mounted session/conversation endpoints.
- Confirms a second principal cannot read the first principal's conversation (404 non-disclosure).
- Cleans up the test-owned principal identities and Landing resources.

Added `tests/landing/run_phase4_composition.sh` as a repeatable focused runner.

## Integration constraints verified from producer branches

- Chat 00 PR #61 is a one-file composition-root integration based on Chat 03 PR #44. It registers the Landing router and startup recovery hook; it explicitly keeps Landing principal-only until Chat 06's trusted guest actor resolver is integrated.
- Chat 06 guest lifecycle/data routes exist in separate PR ancestry (#55 → #59); they are not yet the Landing actor resolver and are not assumed to grant Landing access.
- Chat 05 PR #54 provides capability-card projection, but its description says the shared Landing runtime capability endpoint/response envelope is not yet available for live HTTP wiring.
- Chat 02's hero branch (#42) is a separate stacked frontend lineage; a merged real application/browser candidate is not yet established.
- Chat 01 renderer/rig/facial-expression branches remain independently stacked; browser/device acceptance is not inferred from isolated Blender or Playwright producer tests.

## Verification

- The Wave A test and runner are authored.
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
