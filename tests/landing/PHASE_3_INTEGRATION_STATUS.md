# WS-07 Phase 3 — Backend Integration Conformance

**Status: IMPLEMENTATION COMPLETE — verification and final integration acceptance remain pending.**  
**Scope:** WS-07-owned `tests/landing/**` and `frontend/tests/e2e/**` only.  
**Phase 2 baseline:** PR #57 head `43e2e7a6fed8db13029980acd193bdec280a6638`.

## Phase 3 objective

Exercise published producer interfaces at their public boundaries, using isolated test applications, real repository persistence and browser-level adapter integration. This phase adds independent backend integration and tenant-security conformance without duplicating production implementations or taking ownership of shared composition roots.

## Implemented test slices

### WS-03 — Landing task/conversation API

PR #62 (`feat/chat07-phase3-backend-integration-conformance`):
- Mounts the actual WS-03 router in an isolated FastAPI test application; does not modify Chat 00's `app/main.py`.
- Exercises real persistence for task admission, idempotency replay/conflict, required idempotency key, cancellation and ordered SSE replay.
- Verifies execution remains denied while the Landing runtime is informational-only.
- Verifies client-supplied actor/owner/access-tier/permissions do not become server-authoritative task projection fields.
- Verifies cross-principal task, event-stream and conversation requests return non-disclosing 404 responses.
- Verifies implicit legacy-local identity is rejected.
- Provides `tests/landing/run_phase3_integration.sh`.

The worker is held at the queue boundary so lifecycle and ownership assertions are deterministic. This is not model-provider certification.

### WS-06 — Guest identity and guest-owned data

PR #64 (`feat/chat07-phase3-ws06-guest-integration`), based on Chat 06 PR #59:
- Exercises the actual mounted guest-trial application routes and repository database.
- Rejects caller-supplied guest/principal/permission ownership fields.
- Verifies a guest cannot read, update or delete another guest's trial record.
- Verifies revocation blocks subsequent guest data reads and writes.
- Cleans up test-created guest identities.
- Provides `tests/landing/run_ws06_guest_integration.sh`.

### WS-04 — Voice conversation and speech output adapter

PR #66 (`feat/chat07-phase3-ws04-voice-integration-v2`), based on Chat 04 PR #47:
- Connects the actual `VoiceConversationController` to the actual `createCharacterSpeechOutput` adapter in a browser-level test.
- Verifies final speech is not submitted before explicit confirmation.
- Verifies edited Hindi transcript and locale flow through the existing response and speech-output adapters.
- Verifies fallback metadata and output stop lifecycle return to the controller.

### WS-05 — Capability card projection

Chat 05 PR #54 already contains browser tests for the published projection boundary:
- Landing v1.0.0 metadata mapping and strict SemVer.
- Guest A0/guest-allowed filtering and principal projection privacy.
- All-or-nothing list normalization, malformed metadata rejection and unknown maturity handling.
- Recommendation ordering limited to known catalogue IDs.

WS-07 does not copy the producer's tests or create a second capability registry. The shared Landing HTTP capability endpoint is not yet available for end-to-end HTTP wiring.

## Remaining cross-workstream integration limits

| Boundary | Status / dependency |
|---|---|
| WS-01 companion renderer | Producer rig/asset work is progressing, but final shared renderer/landing projection contract and physical-device evidence are not yet a stable Phase 3 integration target. |
| WS-02 landing browser flow | Full task/session browser integration depends on Chat 00 central route composition and Chat 06 guest-session integration in the shared application. |
| Chat 00 composition root | WS-07 does not mount producer routes in production or modify `backend/app/main.py`; this remains Chat 00-owned. |

These are explicit downstream integration dependencies, not reasons to duplicate producer implementations in WS-07.

## Verification status

- The test slices are authored against the current producer branch interfaces.
- **No full-checkout execution or exact-head passing CI is claimed.**
- Root `tests/landing/**` is not currently included by the existing backend CI discovery/path filters; the dedicated runners are provided, and shared CI wiring remains a coordinated integration task.
- Chat 00's Phase 2 SemVer schema defect remains separately tracked; WS-07 does not edit Chat 00-owned schemas.
- No merge, production deployment, security certification or final acceptance is claimed.

## Phase 3 result

**Implementation: COMPLETE for the published and independently testable WS-03, WS-04, WS-05 and WS-06 interfaces.**  
**Verification/acceptance: PENDING** exact-head execution, shared CI discovery, Chat 00 route composition and the downstream WS-01/WS-02 integrated browser/renderer boundary.

All changes remain within WS-07-owned test paths. PRs #62, #64 and #65 remain separate draft test contributions on their respective producer branches; no PR is merged automatically.
