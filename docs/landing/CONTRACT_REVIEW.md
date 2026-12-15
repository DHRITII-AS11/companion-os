# Phase 2 Shared Contract Review and Acceptance Evidence

**Phase:** 2 — Shared Technical Contracts  
**Contract version:** 1.0.0  
**Review type:** Internal consistency, schema and architecture traceability review  
**Status:** Contract baseline drafted; exact-head CI and validator verification pending.

## 1. Scope

Phase 2 converts Phase 1 architecture requirements into versioned API, identity, task, event, capability, policy/approval, model/retrieval, audit and frontend-state contracts. It is documentation/schema-only. It does not implement endpoints, tables, migrations, queues, workers, guest sessions, model routing, retrieval changes or UI behavior.

## 2. Source-of-truth audit

Reviewed Phase 1 architecture baseline:
- `docs/landing/ARCHITECTURE.md`
- `docs/landing/architecture/COMPONENT_MODEL.md`
- `docs/landing/architecture/TRUST_AND_AUTONOMY.md`
- `docs/landing/architecture/RUNTIME_AND_FAILURES.md`
- `docs/landing/architecture/DECISIONS_AND_OPEN_QUESTIONS.md`

Reviewed existing code boundaries on `main`:
- `backend/app/schemas.py`
- `backend/app/auth_routes.py`
- `backend/app/security.py`
- `backend/app/agent_runtime.py`
- `backend/app/agent_tools.py`
- `backend/app/llm.py`
- `backend/app/knowledge_library.py`
- `backend/app/models.py`
- `frontend/src/api.ts`
- `backend/app/main.py`

## 3. Traceability

| Contract requirement | Contract document | Result |
|---|---|---|
| Request/response/error envelope and endpoint surface | API_CONTRACTS.md | Defined |
| Conversation/task/step/approval states | API_CONTRACTS.md + schemas | Defined |
| Event envelope, sequence, replay and SSE | API_CONTRACTS.md + event schema | Defined |
| Capability metadata and typed schemas | CAPABILITY_AND_POLICY_CONTRACTS.md + schema | Defined |
| Policy decision and plan-bound confirmation | CAPABILITY_AND_POLICY_CONTRACTS.md + approval schema | Defined |
| Principal/guest identity and access tiers | IDENTITY_AND_AUDIT_CONTRACTS.md + identity schema | Defined |
| Model routing and retrieval interfaces | MODEL_AND_RETRIEVAL_CONTRACTS.md | Defined |
| Audit schema and redaction | IDENTITY_AND_AUDIT_CONTRACTS.md + audit schema | Defined |
| Frontend state machine and transport | FRONTEND_STATE_MACHINE.md | Defined |
| Inherited open questions and decisions | CONTRACT_DECISIONS.md | Resolved or explicitly deferred |

## 4. Mandatory safety invariants

- Browser and model cannot set actor, owner, access tier, permission or policy outcome.
- Guest is not implemented by treating missing auth as a principal or by exposing the master credential.
- Retrieval filters by actor before content enters model context.
- Model output is schema-validated proposal data, never executable authority.
- Only trusted registered capability IDs and versions can be invoked.
- A2/A3 confirmation binds actor, task, step, plan revision, capability version, argument digest, target/effect and expiry.
- Approval is one-time and consumed transactionally; plan changes invalidate it.
- Event stream is replayable but not authoritative; task snapshot and persisted sequence are authoritative.
- Unknown side-effect outcomes reconcile before retry; idempotency keys protect task admission and approval decisions.
- Audit events redact secrets, prompts, raw content and sensitive arguments.
- Existing workspace and current API/auth behavior remain unchanged.

## 5. Schema validation

Normative JSON Schemas live under `docs/landing/contracts/schemas/` and declare JSON Schema Draft 2020-12. `scripts/validate_landing_contracts.py` checks the schema inventory, JSON parsing, top-level structure, required-property consistency, local-only references, task/event enum consistency and required contract documents. This is a structural CI guard, not a replacement for full runtime payload validation; implementation workstreams must add validator-backed request/response and event fixture tests before enabling the endpoints.

## 6. Known implementation gaps (not silently accepted)

- Guest session issuance/storage/revocation is not present in current auth implementation.
- Landing task, approval, event persistence and SSE endpoints are not implemented.
- Current agent runtime does not yet expose the complete landing capability metadata and digest-bound approval model.
- Current model adapter does not yet implement purpose-specific landing schema routing.
- Current knowledge library does not implement the entire proposed retrieval interface or private-memory consent controls.
- Existing frontend transport does not yet include the proposed typed SSE parser.
- No new database schema, retention schedule, step-up authentication, queue or deployment is introduced in this phase.

## 7. Internal review and workstream adoption

### Internal contract review

The contract set was rechecked against the Phase 1 architecture and the Phase 0 implementation inventory. The following consistency points are confirmed:

- Endpoint envelopes, resource identifiers, task/step states and event names are aligned across the API document and normative schemas.
- Task event sequence/replay semantics agree with the frontend reconnect/snapshot behavior.
- Guest identity remains distinct from principal identity; guest access is limited to public A0 capabilities.
- Capability discovery is explicitly non-authoritative; server policy and ownership checks remain mandatory at execution time.
- Approval binding includes actor, task, step, plan revision, capability version, canonical arguments/target and expiry.
- Model output and retrieved content remain untrusted inputs; neither can grant permissions or directly execute capabilities.
- Audit/event payload guidance excludes hidden reasoning, credentials, raw prompts and sensitive content.
- Deferred implementation decisions are explicitly identified rather than silently represented as existing functionality.

### Workstream adoption register

No workstream-specific review or adoption evidence is present in the repository or PR review history as of this review. The contracts are therefore technically defined but are **not yet confirmed as adopted by their consuming workstreams**.

| Workstream | Owner chat | Required contract touchpoints | Adoption status | Evidence |
|---|---|---|---|---|
| WS-01 | Chat 01 — 3D Companion | Companion state projection, task/step progress, approval/degraded presentation | NOT REVIEWED | No workstream sign-off recorded |
| WS-02 | Chat 02 — Landing UI | API envelopes, task state machine, event stream/replay, guest UI boundary | NOT REVIEWED | No workstream sign-off recorded |
| WS-03 | Chat 03 — AI Intelligence | Model/retrieval interfaces, capability registry, policy, approvals, audit | NOT REVIEWED | No workstream sign-off recorded |
| WS-04 | Chat 04 — Voice | Session/actor boundary, task lifecycle, progress events, degraded behavior | NOT REVIEWED | No workstream sign-off recorded |
| WS-05 | Chat 05 — Dynamic Capability Cards | Capability metadata/schema, discoverability vs authorization, risk tiers | NOT REVIEWED | No workstream sign-off recorded |
| WS-06 | Chat 06 — Guest/Auth | Guest/principal identity, session issuance, ownership, access tiers, approval identity | NOT REVIEWED | No workstream sign-off recorded |
| WS-07 | Chat 07 — Integration/QA | Normative schemas, event replay, idempotency, conformance and acceptance tests | NOT REVIEWED | No workstream sign-off recorded |

Each owner must review the v1.0.0 contract documents relevant to their touchpoints, report conflicts or required changes, and explicitly record adoption or a blocking objection. Silence or the existence of this PR is not adoption.

## 8. Acceptance checklist

- [x] All normative JSON Schemas parse as JSON and pass structural consistency checks.
- [x] Endpoint, task/step status and event names are cross-checked across documents.
- [x] Every Phase 1 contract input is mapped to a versioned contract or explicitly deferred.
- [x] Existing implementation gaps are accurately disclosed.
- [x] Exact-head frontend and backend CI passed on `7e53697a464d49e54a7646b18d3271803738764d` (run `49465156319`; earlier exact-head run `49465118246` also passed).
- [x] Internal contract consistency review completed.
- [ ] WS-01 through WS-07 review and explicitly adopt the shared contracts.
- [ ] Resolve any workstream-raised contract conflicts and rerun exact-head CI.
- [ ] Formal Phase 2 acceptance recorded after adoption evidence is complete.

**Decision: Phase 2 remains IN PROGRESS — BLOCKED ON WORKSTREAM ADOPTION.** The contract definitions, schema validator, internal consistency review and exact-head frontend/backend CI are complete. The required workstream adoption evidence is absent, so Phase 2 is not accepted and Phase 3 is not authorized. Cloudflare preview for this documentation-only PR failed and was not deployed; this is recorded separately and is not the current acceptance blocker.
