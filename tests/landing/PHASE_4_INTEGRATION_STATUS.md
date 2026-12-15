# WS-07 Phase 4 — Cross-Workstream Composition and E2E

**Status: PARTIALLY IMPLEMENTED; exact-head CI now enabled, cross-workstream gates remain open.**  
**Current test base:** Chat 00 composition PR #75 head `ac14d149f5cea2dd7a652064968c3f8e610de87d`.  
**Contract baseline:** Landing v1.0.0.  
**Owned paths:** `tests/landing/**`, `frontend/tests/landing/**`; renderer adapter tests under the WS-07 integration-test path `frontend/tests/e2e/**`.

## Implemented coverage

- **Wave A — real backend composition:** Added `integration/test_ws00_composition.py` against the actual `app.main:app`, not a test-only FastAPI instance. Covers route registration, principal authentication, guest-shaped bearer and dedicated guest-header rejection, cross-principal conversation/task non-disclosure, execution fail-closed, informational task admission, idempotency key validation/replay/conflict, approval fail-closed, cancellation, authenticated SSE ordering, and startup recovery callback handoff. Only the background model worker and recovery callback are deterministic test seams; auth, route handlers, persistence, policy denials and SSE remain real.
- **Wave C — public Landing browser conformance:** PR #79 exact head `123d0d03792e86dc6eeb37767f56e390d3fa6deb`; run `49502041367` succeeded for backend and frontend jobs, including browser acceptance/accessibility and production build. Covers skip-link keyboard access, semantic landmarks, section links, mobile overflow/card layout, reduced-motion switching and missing-IntersectionObserver fallback.
- **Wave E — renderer/card adapter conformance:** PR #82 exact head `833ca5df6474526a2481e2ecec6f44dd9ce268c8`; run `49503875405` succeeded for Companion GLB generation/validation, backend tests, frontend browser acceptance/accessibility and build. Covers semantic-card pointer/focus/selection events, malformed/unavailable cards, task/voice priority and reduced-motion suppression. The fixture does not claim the actual Chat 05 React CapabilityExplorer is mounted in the public Landing.

## Exact-head execution

Chat 00 updated its composition branch to include `tests/landing/**` in the pull-request path filters and a conditional `landing-integration` job that runs `tests/landing/run_phase4_composition.sh`. This WS-07 branch is based on that exact updated Chat 00 head so the focused Wave A suite can be run by Actions rather than silently omitted.

**Pending:** the new branch's exact-head Actions result. Do not infer Wave A pass until the dedicated job completes successfully.

- **Wave E — Chat 04 advanced voice integration:** PR #90 adds WS-07-owned integration tests on Chat 04 Phase 6 head `16819468d376bb3d35f5bf392d7b0f7d69c8b019`. It composes the real `VoiceConversationController` with `createCharacterSpeechOutput`, checks confirmed Hindi transcript submission, incremental WAV segments, cumulative viseme offsets and neural-VAD barge-in. Exact-head workflow run `49571378628` completed successfully on exact head `a8025c018bb1212125595609dabbbebb81381109` (frontend-build and backend-tests both SUCCESS). Chat 04's producer implementation PR #84 reports a successful code head and pending final documentation-head run.
- **New producer interface evidence:** Chat 01 PR #83 adds a shared browser bridge for model loading, speech, interrupt and voice activity, with bounded payload validation and successful producer CI. This bridge is not yet composed with the Chat 04 voice controller inside the public Landing shell.

## Remaining integration gates

| Wave | Remaining work | Why WS-07 cannot safely fabricate it |
|---|---|---|
| A | Exact-head dedicated job must pass on the updated composition base; Chat 00 candidate must also resolve its own producer CI failures and stale Chat 03 ancestry. | Producer-owned failures and composition code belong to Chat 00/03. |
| B | Trusted guest-to-Landing actor resolver integrated by Chat 00, with guest A0, expiry, revocation and non-disclosure tests through actual Landing routes. | Guest trial lifecycle/data isolation and principal registration are not the actor resolver. |
| C | One integrated frontend/backend application candidate with task submission, stream/reconnect/replay and existing-workspace regression. | Current green browser suite targets the separate Chat 02 frontend branch. |
| D | Trusted capability metadata endpoint plus canonical registry/policy binding, then live HTTP-to-card projection tests. | Empty catalogue/fail-closed behavior is not a live registry. |
| E | One composed task → authoritative state → renderer/viseme → Chat 04 voice lifecycle path in the public Landing. | Renderer/card adapter coverage is not the full public-Landing voice composition. |

## Verification boundaries

- Green runs cited above belong to exact PR #79 and #82 heads; PR #90 adds a separate exact-head green voice integration run.
- The new Wave A branch has not yet produced an exact-head result; Chat 00's current job-level `hashFiles()` conditional prevents workflow jobs from starting, reported on PR #75 comment `7738957221`.
- No device, microphone, supported-browser matrix, visual identity, deployment or production certification is claimed.
- No producer implementation, shared schema, workflow, auth core, central composition code or other workstream-owned production path is changed by this branch.
- No approvals, merges or releases are performed.

**Disposition:** Phase 4 implementation is advanced, with a verified cross-adapter voice integration suite.  It is not complete until guest actor resolution, trusted live capability metadata, combined app composition and one integrated task→renderer→voice journey pass on a single application SHA.
