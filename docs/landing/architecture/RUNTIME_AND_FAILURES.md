# Runtime Lifecycle, State and Failure Semantics

**Phase:** 1 — Architecture  
**Status:** Proposed; concrete event/API/database contracts are Phase 2.

## Task lifecycle

    Received -> Validating -> Interpreting -> Planning -> PolicyCheck
        PolicyCheck -> AwaitingApproval -> Executing (if approval required)
        PolicyCheck -> Executing (if already authorized)
        Executing -> Verifying -> Completed
        Executing/Verifying -> PartiallyCompleted | Failed | Cancelled
        Any validation failure -> Rejected

## Task invariants

- Every task has a stable ID and belongs to one principal or explicitly anonymous scope.
- State transitions are server-owned, validated and persisted.
- Plan revision is immutable once approval is requested.
- Every step records capability ID/version, normalized argument hash, actor, policy decision, attempts, timestamps and outcome.
- Unknown side-effect outcome is reconciled before retry.
- Retries are bounded and allowed only for retry-safe or idempotent operations.
- Cancellation prevents future eligible steps but cannot erase committed side effects.
- Completion requires capability-specific verification, not a successful model response.

## State ownership

| State | Authority | Persistence expectation |
|---|---|---|
| Messages/conversation refs | Conversation service | Existing persistence where supported; new fields via reviewed migration |
| Task/plan lifecycle | Orchestrator | Durable server-side state for multi-step work |
| Approval decisions | Policy/approval service | Durable, one-time, plan-revision-bound |
| Identity/access tier | Auth/session subsystem | Server-side resolution |
| Capability metadata | Trusted registry/config | Versioned and reviewed |
| Memory/retrieval provenance | Knowledge/memory services | Principal-scoped, retention-aware |
| Avatar/voice state | Client presentation | Ephemeral; never execution authority |
| Audit events | Audit subsystem | Append-oriented, access-controlled, redacted |

## Event stream requirements

A stream is a delivery mechanism, not the source of truth. Events must be correlated to task/conversation IDs, monotonically sequenced per task, typed/schema-versioned, replay-safe, free of secrets, reconnectable by cursor and supplemented by an authoritative task snapshot.

Candidate categories (illustrative, not contracts): task accepted, plan proposed, approval required, step started, progress update, step completed/failed, verification completed, task completed/partially completed/cancelled, recoverable error.

SSE is a reasonable initial candidate because the browser primarily receives progress. WebSocket is justified only if bidirectional streaming requirements outweigh complexity. Validate hosting/proxy limits, auth transport, reconnect and testability before locking the choice in Phase 2.

## Failure matrix

| Failure | Required behavior | Unsafe behavior |
|---|---|---|
| Invalid request | Normalized validation error | Send malformed prompt to model |
| Missing/expired session | Require valid session or restricted guest path | Treat anonymous as authenticated |
| Model unavailable | Supported fallback or explicit degraded error | Fabricate model/tool result |
| Invalid model schema | Reject, bounded retry, safe failure | Execute partial/unknown arguments |
| Retrieval unavailable | Continue only if task permits; disclose limitation | Claim source grounding |
| No authorized retrieval | State no authorized evidence is available | Leak private document existence |
| Capability unavailable | Mark blocked with reason | Pretend completion |
| Permission denied | No side effect; safe denial | Retry with broader credentials |
| Tool timeout, outcome unknown | Reconcile authoritative state | Blindly retry payment/message/delete |
| Partial execution | Preserve verified steps and report partial state | Mark whole task complete |
| Stream disconnect | Reconnect and fetch snapshot/events | Lose state or duplicate actions |
| Database unavailable | Fail closed for protected mutations | Execute without durable audit |
| Cancellation | Stop future steps; reconcile in-flight work | Claim side effects rolled back |

## Observability

Correlate gateway, task, model, retrieval, capability and verification stages. Measure request/task latency, provider latency/cost, retrieval latency/quality, capability success/denial/timeout, approval wait, reconnects and partial completion. Redact secrets, access tokens, uploaded content and sensitive prompt fragments.

## Degraded-mode hierarchy

1. Full authorized model + retrieval + tools.
2. Model + authorized retrieval, no action capability.
3. Deterministic application logic + authorized retrieval.
4. Text-only conversational fallback with explicit limitations.
5. Clear unavailable state if no safe useful path exists.

Never silently switch to a lower-assurance mode while retaining claims associated with full capability.
