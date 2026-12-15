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

## 7. Acceptance checklist

- [x] All normative JSON Schemas parse as JSON and pass structural consistency checks locally.
- [x] Every endpoint and status/event name is cross-checked across documents.
- [x] Every Phase 1 contract input is mapped to a versioned contract or explicitly deferred.
- [x] Existing implementation gaps are accurately disclosed.
- [ ] Exact-head frontend and backend CI pass.
- [ ] Internal contract consistency review passes.

**Decision:** Phase 2 remains **IN PROGRESS** until the repository CI validator and exact-head frontend/backend checks pass and the final consistency review is recorded. No Phase 3 work is authorized by this review.
