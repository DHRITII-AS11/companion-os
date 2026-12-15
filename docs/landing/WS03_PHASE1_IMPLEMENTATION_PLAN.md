# WS-03 Phase 1 Implementation Plan

**Workstream:** Chat 03 — AI Intelligence and Agent Orchestration  
**Phase:** 1 — Intelligence Gateway implementation  
**Contract baseline:** Phase 2 v1.0.0, frozen on `docs/landing-phase2-contracts`  
**Implementation branch:** `feat/landing-ws03-intelligence-gateway`  
**Phase 0:** Formally accepted by Chat 00 on 2026-12-15.

## Objective

Implement the backend-owned Intelligence Gateway and orchestration interfaces for the Living Intelligence Landing without replacing existing Companion OS services or creating a second model/tool stack.

## Non-negotiable design constraints

1. Reuse `backend/app/llm.py` behind an adapter protocol; no browser-to-provider calls and no unapproved automatic provider failover.
2. Treat all model output, user input, retrieved text and capability output as untrusted proposal/data. Only deterministic backend policy may authorize a capability.
3. Reuse the current specialist catalogue, Knowledge Library and registered-tool runtime. Do not create an independent executable capability registry or alternate tool authorization path.
4. Landing v1 retrieval uses only actor-authorized conversation, Knowledge Library and explicitly public catalogue sources. Private Memory is excluded by default.
5. Resolve identity server-side. Until Chat 06 supplies its guest actor/session resolver, routes must fail closed for guest sessions and must never interpret missing authentication as a guest.
6. A2/A3 actions require server-side policy and exact plan-bound approval. A3 remains denied until an accepted step-up authentication mechanism exists. A4 is always denied.
7. Task snapshots and persisted event sequence are authoritative. SSE is a replayable projection only.
8. Do not change global route registration, auth/session issuance, global capability registry, frontend, voice or 3D surfaces from this workstream.
9. Do not edit PR #41 or `main`. All implementation stays on this feature branch and is submitted for review with exact-head CI.

## Delivery sequence

### WS03-P1.1 — Architecture seam and adapter foundation
- Define package interfaces for actor context, model policy, model request/response, context envelopes and orchestration service dependencies.
- Implement an adapter protocol wrapping `llm.complete_json`.
- Add purpose-specific budgets, strict bounded output parsing, correlation identifiers and redacted telemetry hooks.
- Do not emit prompts, credentials, provider headers or raw context into logs.
- Add deterministic fake adapters only in tests; production fallback must be explicit and truthful.

### WS03-P1.2 — Authorized context and retrieval
- Reuse Knowledge Library chunking/ranking without calling route handlers.
- Apply actor ownership/access filtering before loading document text.
- Return only contract-shaped results with stable opaque source references, chunk/page locator, ranking score and `access_checked=true`.
- Keep private memory out of landing context unless Chat 00 accepts a separate consent contract.
- Add adversarial retrieved-content tests and cross-principal access tests.

### WS03-P1.3 — Task and event orchestration
- Implement typed task/step state transitions, stable opaque UUIDs, durable task snapshots, ordered append-only events, replay cursor and cancellation semantics.
- Implement principal-scoped ownership checks for every parent and child lookup.
- Implement idempotent task admission with request-body conflict detection.
- Implement persistence/migrations only after Chat 00 confirms the shared schema/migration seam.
- Guest-scoped persistence is deferred to the Chat 06 actor/session contract; no local-principal substitution.

### WS03-P1.4 — Policy, approvals and registered capabilities
- Wrap the existing registered-tool runtime through an approved internal service seam; do not import/call FastAPI route handlers.
- Validate capability ID/version, bounded input schema, current actor, permissions, risk tier, feature availability, and result schema.
- Bind approval to actor, task, step, plan revision, capability version, canonical argument digest, target/effect digest and expiry.
- Consume approval once in the same transaction as step admission/execution claim.
- Revalidate policy immediately before invocation. Invalidate approvals on any plan/policy/capability/owner change.
- Fail closed on unknown capability, unknown tier, missing permission, stale approval or policy error.

### WS03-P1.5 — API integration and evidence
- Publish the landing router for Chat 00 to register from the central FastAPI composition root.
- Add schema-backed request/response/event conformance tests, model-evaluation fixtures, prompt-injection regressions, ownership tests and failure-recovery tests.
- Coordinate guest actor integration with Chat 06 and contract/event integration with Chat 00/07.
- Submit a PR with exact-head CI, test evidence, security limitations and unresolved dependency list.

## Cross-workstream dependencies and current status

| Dependency | Owner | Chat 03 handling |
|---|---|---|
| Central FastAPI router registration | Chat 00 | Deliver router; no edit to protected composition root |
| Guest actor/session resolver | Chat 06 | Principal-only adapter initially; reject unsupported guest requests |
| Global capability registry and policy ownership | Chat 00 / designated owner | Reuse existing registered runtime; no duplicate registry |
| Landing UI and SSE consumer | Chat 02 / Chat 07 | Follow v1.0.0 event contract; publish server interface |
| Voice lifecycle and audio retention | Chat 04 | No ownership or implementation in WS-03 |
| Capability-card UI | Chat 05 | Provide safe server-filtered metadata only through approved interface |

## Acceptance gates

- The implementation conforms to the frozen v1.0.0 contracts.
- Existing kernel, mission and agent APIs remain compatible.
- No model output directly authorizes or executes a capability.
- No private memory or cross-tenant retrieval leaks into landing context.
- Approval is plan-bound, one-time, replay-safe and transactionally consumed.
- Task state and event replay are durable and concurrency-safe.
- Prompt injection, malformed output, stale approval, duplicate requests, ownership denial, worker interruption and uncertain side-effect outcomes have regression coverage.
- Exact-head GitHub push and PR CI both pass.
- Chat 00 and relevant dependent workstreams review the integration seams before merge.

## Explicit non-claims

Phase 1 implementation does not by itself certify production model-provider credentials/configuration, independent penetration testing, RAG quality, deployment, production SLOs, guest session support, A3 step-up or production readiness.
