# Phase 2 Contract Decisions and Resolution Register

**Phase:** 2 — Shared Technical Contracts  
**Contract version:** 1.0.0  
**Status:** Proposed decisions for workstream adoption; no runtime implementation is implied.

| ID | Question inherited from Phase 1 | Phase 2 decision | Reason / guardrail |
|---|---|---|---|
| COS-C01 | Landing route and API boundary | New frontend shell/route; API namespace `/api/v1/landing` | Preserves existing authenticated workspace and existing API compatibility |
| COS-C02 | Guest behavior | Restricted anonymous session; public A0 only; no private retrieval, memory or side effects | Current auth implementation has no guest session; do not disguise missing auth as guest |
| COS-C03 | Guest persistence | Ephemeral, session-scoped; expires with guest session; no cross-session continuity or account conversion in v1 | Avoids accidental anonymous data retention and account-linking complexity |
| COS-C04 | Capability cards | Discoverable, server-filtered registered capabilities; availability and permissions are separate | Prevents UI metadata from becoming authorization |
| COS-C05 | Progress detail | User-facing summaries, step state and verified evidence only; no hidden reasoning | Useful progress without leaking prompts, secrets or internal traces |
| COS-C06 | Companion states | idle, listening, planning, working, awaiting approval, speaking, degraded, error | Presentation-only states; server task status remains authoritative |
| COS-C07 | Service boundary | Registry adapters call existing application services, not route handlers | Avoids route coupling and duplicate business logic |
| COS-C08 | Durable task store | Logical contract requires durable server-side task, approval and event records; storage mapping/migration is Phase 4 implementation design | Phase 1 requires durable state; Phase 2 fixes interface semantics without prematurely choosing tables |
| COS-C09 | Worker/queue | v1 contract is asynchronous-capable; execution may be synchronous for short work, but task API always returns stable task ID and durable state | Supports future worker extraction without changing clients; no queue/Redis assumed |
| COS-C10 | Stream transport | SSE over authenticated fetch streaming; replay via per-task sequence cursor and snapshot endpoint | Primarily server-to-browser progress; avoids WebSocket complexity and native EventSource auth-header limitation |
| COS-C11 | Limits | 12k message chars, 20 plan steps, 50 default/100 max page, 100 default/500 max event replay page; deployment quotas configurable | Explicit bounded contracts; runtime values must be validated against middleware and load tests |
| COS-C12 | Observability | Structured request/task/step correlation and append-oriented redacted audit events; concrete vendor/retention later | No observability vendor/retention evidence in Phase 0 |
| COS-C13 | Auth lineage | Reuse current principal token interface; no auth PR lineage is selected or merged by Phase 2 | Phase 0 candidate PR #31→#32 was not accepted; do not bind contracts to unreviewed auth branch |
| COS-C14 | Privileged roles/tenant boundary | Principal/guest/system actor kinds; ownership is per principal or guest session; role grants remain server-side | Prevents client-selected tenant/owner and keeps role model independent |
| COS-C15 | A3 step-up | Contract reserves server-side step-up requirement; mechanism and supported factors are a pre-launch security decision | Current auth evidence does not establish MFA/step-up |
| COS-C16 | Provider/model | Reuse optional OpenAI-compatible adapter; purpose-specific schema-validated calls; deterministic fallback only where semantics allow | Matches current configuration and truthful degraded mode |
| COS-C17 | Retrieval sources | v1 source classes: conversation, knowledge library and public catalog; private memory opt-in excluded by default | Existing knowledge library is not a managed vector DB; privacy consent needs separate review |
| COS-C18 | Evaluation | Versioned eval suite required for task success, grounding, tool selection, refusal correctness, latency and cost; dataset ownership/sampling is Phase 4 | No approved eval set identified in Phase 0 |
| COS-C19 | Durable memory | Not part of landing v1 by default; requires explicit opt-in, provenance, inspect/correct/delete and retention contract before enablement | Avoids implicit memory writes |

## Contract adoption rules

- Every workstream consuming these interfaces must pin contract version 1.0.0.
- A change to status/event meaning, required fields, authorization semantics or idempotency is breaking and requires a major version.
- Additive optional fields are backward-compatible only if clients safely ignore them.
- Examples are illustrative; JSON Schemas under `docs/landing/contracts/schemas/` are normative where they cover the same object.
- Phase 3 assigns file and branch ownership; Phase 4 implementation may refine storage/operations only without violating these contracts.
- No independent workstream may invent event names, status values, API envelopes or approval semantics.
