# WS-03 Status and Ownership

**Owner:** Chat 03 — AI Intelligence and Agent Orchestration Engineering Workstream  
**Phase 0:** COMPLETE — FORMALLY ACCEPTED by Chat 00 on 2026-12-15  
**Phase 1:** CHAT 03 IMPLEMENTATION SUBSTANTIALLY COMPLETE — owned implementation and regression coverage are committed; external runtime wiring and final acceptance remain open  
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

- Latest implementation checkpoint before this status update: `7a6bbd6413ecc7968b19c1fcdb3ffc4aedc89aee`.
- P1.1 adapter foundation: typed adapter over the existing `app.llm.complete_json`; strict purpose-specific output schemas for synthesis, intent classification, plan proposals and capability argument drafts; bounded JSON, purpose budgets, correlation IDs and metadata-only telemetry. The shared LLM transport still has a fixed 45-second timeout, so shorter adapter deadlines are validated but not enforced at the HTTP transport.
- P1.2 authorized retrieval: principal ownership is applied in SQL before document payloads are loaded/ranked; bounded candidate and serialized context sizes; safe page/score normalization; stable opaque source refs; citation allow-list; retrieved prompt-injection regression and cross-principal tests. Private Memory remains excluded.
- P1.3 orchestration: principal-owned conversation/task snapshots and ordered persisted events on existing `Resource` rows; body-digest idempotency with principal row locking on databases supporting `FOR UPDATE`; conditional task transitions/cancellation; owner preauthorization before SSE; correct SSE frame delimiters; frozen v1 message projection and cursor pagination. Conversation finalization locks the conversation row only for the final write transaction.
- P1.3 recovery: added `recover_pending_tasks(process_task=...)` to resume persisted accepted tasks and reclaim stale informational planning tasks with compare-and-swap and a persisted recovery event. The eligible candidate query excludes fresh planning leases before applying its batch limit, preventing accepted-task starvation; callback failures are isolated so one task cannot abort the batch. Tests cover accepted-task resume, stale-vs-fresh planning behavior, recovery fairness, callback fault isolation and bounded recovery parameters. Chat 00 must call this hook from application startup/lifespan; the workstream does not edit the composition root.
- P1.4 policy/capability seam: added typed interfaces for canonical registry, deterministic actor policy, plan-bound one-time approval consumer and canonical executor. Added non-executable plan proposal validation against actor-visible registry descriptors; A2/A3 approval gating, A3 step-up gating and A4 denial. Invocation idempotency binds target/effect digest; plan revision types and proposed arguments are validated/bounded before policy evaluation. No second registry or executor is created. The service remains unconfigured until the canonical runtime owner injects the approved implementations.
- P1.5/P1.6 evidence: tests cover adapter budgets/schema/failures/telemetry redaction, retrieval ownership/bounds, prompt injection, task lifecycle/idempotency/cancellation, SSE framing and ownership, full-history cursor pagination beyond 200 messages, plan proposal allow-listing/argument bounds, approval/risk gating, invocation effect-bound idempotency and accepted/stale task recovery.
- Earlier push/PR CI runs were cancelled by subsequent pushes and are not used as validation evidence. The previous head `40f3d75168b138ea20020382e552c5000d2bbf27` passed both exact-head push CI run `49491668897` and PR CI run `49491676366`. History-preservation and recovery-fairness follow-up commits require fresh exact-head CI; no pass is claimed for the newer head until both workflows finish.
- PR #44 remains draft, open and unmerged. No change to `main`, no deployment claim.

### Remaining integration and acceptance gates

- Chat 00 owns central router registration in `backend/app/main.py`; this workstream deliberately does not register its own router.
- Chat 06 owns the guest actor/session resolver; unsupported guest sessions continue to fail closed.
- The typed capability seam is implemented, but canonical registry/policy/approval/runtime bindings have not been supplied. Capability execution remains disabled and the approval endpoint continues to reject requests until those bindings are integrated and tested.
- Chat 00 must invoke the persisted-task recovery hook during application startup. Until then, recovery is implemented as a callable service, not an automatically scheduled worker.
- PostgreSQL-specific concurrent idempotency and worker-race tests remain outstanding; SQLite does not provide equivalent row-level `FOR UPDATE` behavior.
- Conversation history is now preserved without silent 200-message truncation and exposed through 50-message cursor pagination. Long-term archival/retention policy is still not defined. Per-task events are bounded to 500 and admission fails closed at the event limit.
- Shared LLM transport deadline remains fixed at 45 seconds pending a coordinated change to the shared LLM client.
- Chat 07 independent contract/integration validation and Chat 00 explicit Phase 1 acceptance remain outstanding. These are final review gates, not permission to duplicate other workstreams' ownership.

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

Phase 1 implementation work is being completed before the final approval stage, per the project execution instruction. Do not treat a pending external integration as permission to duplicate another workstream's ownership. Final acceptance remains separate: contract conformance, security regression tests, documentation, exact-head push CI and PR CI must pass; cross-workstream dependencies must be wired by their owners; then Chat 00 explicitly accepts the Phase 1 PR. No merge or deployment is authorized by the Phase 0 ruling.


## Phase 3 — component ownership and repository mapping

- **Status: COMPLETE — ownership recorded.**
- Ownership register: `docs/landing/WS03_PHASE3_OWNERSHIP.md`.
- Chat 03 owns `backend/app/landing/intelligence/**`, `backend/app/landing/orchestration/**`, the listed WS-03 regression tests, and WS-03 documentation.
- Delivery branch remains `feat/landing-ws03-intelligence-gateway`; PR #44 remains the draft delivery vehicle.
- Protected shared paths and receiving owners are recorded: Chat 00 (composition root, startup recovery, canonical runtime/shared policy and shared LLM coordination), Chat 06 (guest identity/session), Chat 02 (landing UI), Chat 01 (3D), Chat 04 (voice), Chat 05 (capability cards), and Chat 07 (independent integration QA).
- Phase 3 is ownership and boundary assignment only. It does not authorize Chat 03 to edit protected shared files, change the frozen v1.0.0 contract, merge, deploy, or claim final acceptance.
- Cross-workstream wiring, independent conformance validation and final acceptance remain deferred to their implementation/integration owners and the final approval stage.
