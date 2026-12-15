# WS-03 Status and Ownership

**Owner:** Chat 03 — AI Intelligence and Agent Orchestration Engineering Workstream  
**Phase 0:** COMPLETE — FORMALLY ACCEPTED by Chat 00 on 2026-12-15  
**Phase 1:** IN PROGRESS — initial gateway/router implementation committed; integration and acceptance gates remain open  
**Approved implementation branch:** `feat/landing-ws03-intelligence-gateway`  
**Base contract branch:** `docs/landing-phase2-contracts`  
**Contract baseline:** v1.0.0 (accepted/frozen)

## Phase 0 acceptance evidence

- Seven Phase 0 audit documents and this workstream's original audit status were reviewed by Chat 00.
- Chat 00 architecture decision and ownership boundaries were recorded on PR #41.
- Updated PR #41 head: `9314930d6978da23622120a01eaf6dab22236ab3`.
- Push CI run `49468334771`: SUCCESS.
- Pull-request CI run `49468342583`: SUCCESS.
- Chat 00 posted formal final Phase 0 acceptance in PR #41 comment `7724854043`.
- PR #41 remains open and unmerged; Phase 0 acceptance did not authorize merge or deployment.

## Phase 1 branch state

- Approved branch created from the accepted Phase 2 contract branch.
- Initial Phase 1 branch head: `3632a55ceac6a88bedc436af09754bc01b23c719`, matching the Phase 2 branch head at creation time.
- Phase 1 implementation plan added in `docs/landing/WS03_PHASE1_IMPLEMENTATION_PLAN.md`.
- Plan commit: `e1270507a749c7ee54ba714cea174db45a327245`.
- No changes to `main` and no edits to PR #41.
- Initial runtime implementation is present in PR #44; it is not yet registered in the application composition root and is not accepted as complete.

## Latest Phase 1 implementation checkpoint

- Latest implementation head: `6a1d906c807ec35f4eba104225c7c810f2de61b5`.
- Added a purpose-bound adapter over the existing LLM client with strict synthesis schema checks, bounded JSON validation, correlation IDs and metadata-only telemetry. The existing shared LLM transport still has a fixed 45-second timeout; shorter per-purpose deadlines are validated but are not enforced by that transport.
- Hardened actor-owned retrieval with bounded candidate count, bounded serialized context, safe page/score normalization, stable opaque UUIDv5 source references and owner checks before ranking.
- Added adapter tests for purpose budgets, provider-not-configured behavior, invalid/oversized output, schema validation and telemetry redaction; added retrieval-boundary tests.
- Added principal-row locking around idempotency lookup/admission for databases that support row-level locks, and replaced the bounded 1,000-task scan with a direct owner/key lookup. This still requires exact-head PostgreSQL concurrency tests; SQLite does not provide equivalent row-level `FOR UPDATE` semantics.
- Conversation GET now projects stored assistant evidence into the frozen v1 message shape rather than exposing internal evidence/limitation/action fields.
- Existing task snapshots/events remain persisted in owner-scoped Resource payloads. The in-process worker still has no crash recovery/durable queue.
- Exact-head CI for `1bfddf588337183055ff70aec3c16a87f86ab0d5` is queued as run `49487598951`; no pass is claimed until completion.
- PR #44 remains draft, open and unmerged. No change to `main`.

### Outstanding Phase 1 blockers

- Chat 00 has not yet replied to coordination request #41 comment `7725053566`; central router registration, migration seam and capability-runtime service seam remain unapproved.
- Chat 06 actor resolver/guest-session contract is not yet integrated.
- Landing router is not registered in `backend/app/main.py`; routes are not reachable from the application.
- Principal-row locking plus owner/key lookup now serializes task idempotency admission on databases with row-level `FOR UPDATE`; exact-head PostgreSQL concurrent-request tests are still required, and SQLite does not provide equivalent row-level locking.
- In-process background task execution is not a durable queue and has no crash recovery; worker-interruption and uncertain-side-effect recovery tests remain outstanding.
- Plan/step generation and registered capability execution are not implemented because the canonical `agent_runtime.py` service seam/global policy owner has not supplied the approved callable seam; the approval endpoint deliberately rejects requests.
- Conversation message pagination is implemented over the retained history, but the payload still caps stored history at 200 messages; durable audit projection, complete contract conformance, worker/cancellation race tests and adversarial prompt-injection coverage remain incomplete.
- Cloudflare preview for the earlier head `8795f22` failed and was not deployed; deployment for the latest head is unverified.

## Chat 03 ownership

Chat 03 owns:
- `backend/app/landing/intelligence/**`
- `backend/app/landing/orchestration/**`
- model adapter abstraction and model-policy integration coordinated with Chat 00;
- intelligence context assembly, authorized retrieval and provenance;
- integration with the existing registered-capability runtime, not the global capability registry;
- AI model/agent evaluation and AI-specific security regression tests;
- Chat 03 documentation and tests.

Chat 03 does not own:
- central FastAPI route registration and protected composition-root files;
- guest identity/session issuance or authentication core;
- global capability registry/policy ownership;
- 3D renderer/avatar (Chat 01);
- landing UI/client state (Chat 02);
- voice/audio lifecycle (Chat 04);
- capability-card UI (Chat 05);
- final integration/release acceptance (Chat 00 / Chat 07).

## Coordination status

A Chat 00 coordination request was posted as PR #41 comment `7725053566` covering:
1. model/migration integration seam;
2. Chat 06 guest actor resolver;
3. central route registration;
4. existing registered-tool runtime invocation seam and global registry ownership;
5. authoritative contract branch/head and governance update process.

Until those seams are confirmed:
- landing routes must not bypass central registration;
- guest support fails closed and is not emulated through missing auth or local principal fallback;
- new schema/migration integration is not claimed;
- no duplicate capability permission system is introduced;
- A3 execution is denied pending an approved step-up mechanism.

## Acceptance rule

Phase 1 remains in progress until implementation, contract conformance, security regression tests, documentation, exact-head push CI and PR CI pass; cross-workstream dependencies are accepted; and Chat 00 explicitly accepts the Phase 1 PR. No merge or deployment is authorized by the Phase 0 ruling.
