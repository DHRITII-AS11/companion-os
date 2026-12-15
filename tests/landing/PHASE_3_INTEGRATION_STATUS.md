# WS-07 Phase 3 — Backend Integration Conformance

**Status: IN PROGRESS — first independent backend integration slice implemented.**  
**Scope:** WS-07-owned `tests/landing/**` only.  
**Phase 2 baseline:** PR #57 head `43e2e7a6fed8db13029980acd193bdec280a6638`.  
**Producer under test:** WS-03 PR #44 Landing orchestration router; producer code is not copied or modified.

## Phase 3 objective

Exercise real producer interfaces at their public boundaries, using an isolated test application and real repository persistence. Phase 3 expands the static contract suite into backend integration and tenant-security conformance. It does not mount routes in the production composition root, implement guest identity, add capability execution, or substitute mocks for unavailable producer workstreams.

## Implemented in this increment

- Isolated FastAPI harness that mounts the actual WS-03 router without changing Chat 00's `app/main.py`.
- Real database-backed tests for task admission, idempotency replay and conflicting request bodies.
- Required idempotency-key behavior.
- Explicit denial of capability execution while the Landing runtime remains informational-only.
- Client-supplied actor/owner/access-tier/permissions fields cannot become the returned server-authoritative task projection.
- Cancellation transition and ordered SSE event replay.
- Cross-principal task, event-stream and conversation requests return non-disclosing 404 responses.
- Implicit local identity is rejected by the Landing principal resolver.
- Test cleanup removes generated test-owned resources and identities.

The suite deliberately does not replace WS-03's model adapter, retrieval, task store or worker. Model processing is held at the queue boundary so tests can deterministically exercise admission/cancellation and event behavior.

## Producer readiness snapshot

| Producer | Integration test readiness | Current limit |
|---|---|---|
| WS-03 task/conversation API | Partial — exercised by this phase | Central production router registration remains Chat 00-owned; tests mount the router in an isolated app. |
| WS-06 guest/principal identity | Not ready | Guest issuance, expiry/revocation and actor integration must land in Chat 06-owned paths first. |
| WS-05 capability cards | Not ready | No mapped implementation slice; metadata projection cannot be tested end-to-end yet. |
| WS-04 voice lifecycle | Partial producer tests exist | UI bridge and browser/device permission lifecycle are not integrated with the landing shell. |
| WS-01 companion projection | Partial producer tests exist | Final shared renderer integration and physical-device evidence remain outstanding. |
| WS-02 landing UI | Partial producer tests exist | Full real task/session integration requires Chat 00 route and WS-06 session interfaces. |

## Verification status

- Test module is authored against the current WS-03 PR #44 router interface.
- **Not yet executed in a full checkout.** No pass count is claimed.
- The Phase 2 SemVer source-contract defect and Phase 2 CI-discovery gap remain separately tracked.
- This PR does not alter producer code, Chat 00's composition root, shared schemas or CI workflow.
- No cross-workstream E2E or production acceptance is claimed.

## Remaining Phase 3 implementation

- Add independent adapter-boundary checks for WS-04 voice events and WS-01 companion projection where their current exported interfaces are stable.
- Add WS-06 guest/principal integration tests when the owned guest runtime branch is available.
- Add WS-05 capability-card projection tests when its implementation branch is available.
- Add frontend landing browser integration tests after WS-02's stable public route and Chat 00's central route integration are available.
- Execute all tests against the final integrated candidate and record exact-head CI in the later integration/release phase.

**Phase 3 remains IN PROGRESS.**