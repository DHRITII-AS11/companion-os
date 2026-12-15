# Architecture Decisions and Open Questions

**Phase:** 1 — Architecture  
**Status:** Proposed baseline; not implementation approval.

## Decision register

| ID | Decision | Rationale | Status |
|---|---|---|---|
| LAD-001 | Add separate Living Intelligence landing shell; preserve workspace | Existing App.tsx is authenticated workspace | Proposed |
| LAD-002 | Keep gateway/orchestrator in existing FastAPI deployment initially | Avoid premature microservices | Proposed |
| LAD-003 | Model output is advisory; backend policy authorizes actions | Prevent policy escalation | Required |
| LAD-004 | Reuse existing 3D, agent, knowledge, model and auth foundations | Avoid duplication | Required |
| LAD-005 | Actions use registered typed capability adapters | Least privilege, audit and validation | Required |
| LAD-006 | High-impact actions require per-action confirmation | Consent and accountability | Required |
| LAD-007 | Text is baseline; voice/3D are progressive | Accessibility and reliability | Proposed |
| LAD-008 | Task state is server-authoritative; stream is replayable presentation | Recovery across refresh/disconnect | Required |
| LAD-009 | Guest limits are backend-enforced | Client controls are bypassable | Required |
| LAD-010 | No assumed queue, Redis, vector DB, microservice or model fleet | Not established by Phase 0 audit | Required |

## Open questions before Phase 2 contracts

### Product and experience
1. Exact route and entry/exit behavior between public landing, guest and authenticated workspace?
2. Which guest capabilities are allowed, and what persistence/quotas apply?
3. Do capability cards represent always-on services, discoverable tools, or both?
4. What progress detail is useful without leaking internal reasoning or sensitive tool data?
5. Which companion states are needed for listening, thinking, approval, speaking, degraded mode and errors?

### Backend and operations
6. Which domain service methods are stable enough to wrap, and which route-embedded logic needs extraction?
7. What is the durable task store and transaction boundary?
8. Is a worker/queue needed for long tasks, or can initial release remain synchronous with durable checkpoints?
9. Which stream transport fits Cloudflare frontend, Render API, auth and reconnect?
10. Initial request, task, context, provider-cost and rate limits?
11. Which observability backend and audit retention controls are available?

### Identity and security
12. Which reviewed auth PR lineage is the integration base? Phase 0 identified PR #31 -> #32 as a candidate only; neither is accepted here.
13. What guest session and account conversion flow, if any?
14. Exact privileged roles and tenant boundaries?
15. Which action categories launch, and what step-up authentication is required?

### AI and retrieval
16. Which providers/models are enabled per environment, and what fallback exists without configuration?
17. Which retrieval sources are approved, with freshness, citations, access control and deletion propagation?
18. Which evaluation set measures task success, groundedness, tool selection, refusal correctness, latency and cost?
19. Is durable memory opt-in, which categories are allowed, and how can users inspect/correct/delete it?

## Inputs to Phase 2

Phase 2 turns this architecture into versioned, testable shared contracts:
- request/response envelopes and error taxonomy,
- conversation/task/step/approval state schemas,
- event envelope, sequencing and replay,
- capability registry metadata and typed tool schemas,
- policy decision and confirmation payloads,
- model router and retrieval context interfaces,
- identity/access-tier/guest claims,
- audit event schema,
- frontend state machine and API transport behavior.

Do not begin independent workstream implementation against illustrative event names or unresolved payloads. Resolve questions materially affecting interfaces first.

## Phase 1 review checklist

- [x] Existing system reuse and preservation strategy stated.
- [x] Logical architecture and deployment topology documented.
- [x] Request-to-plan-to-policy-to-execution-to-verification lifecycle documented.
- [x] Trust boundaries and identity classes documented.
- [x] Autonomy and confirmation semantics documented.
- [x] State domains, event requirements and failure semantics documented.
- [x] Non-functional requirements and degraded modes documented.
- [x] Phase 2 contract inputs and unresolved decisions recorded.
- [ ] Independent architecture review and repository CI acceptance.
