# Living Intelligence Landing — API Contracts

**Phase:** 2 — Shared Technical Contracts  
**Contract version:** 1.0.0 (proposed baseline)  
**Status:** Draft for integration; no runtime implementation is implied.  
**Depends on:** Phase 1 architecture baseline on `docs/landing-phase1-architecture`.

## 1. Contract boundary

These contracts apply only to the new Living Intelligence Landing namespace. Existing Companion OS endpoints retain their current payloads until separately versioned. The landing client must use the existing central `frontend/src/api.ts` transport conventions; this contract does not authorize a second authentication or ad-hoc fetch layer.

**Base path:** `/api/v1/landing`  
**Media type:** `application/json; charset=utf-8`  
**Time format:** RFC 3339 UTC timestamps (for example, `2026-12-15T04:00:00Z`).  
**Identifiers:** opaque UUID strings (UUIDv4) for landing conversation, task, step, approval and event IDs. Internal SQL integer IDs must not be exposed as landing identifiers.  
**Versioning:** breaking changes require a new major API path; additive optional fields are minor-compatible. Unknown enum values must be handled as unsupported, not guessed.

## 2. Common HTTP behavior

### Request headers

| Header | Requirement | Semantics |
|---|---|---|
| `Authorization: Bearer <token>` | Required except guest-session creation | Existing principal token for authenticated users; short-lived guest session credential for guest sessions. Never accept the master provisioning credential for landing user actions. |
| `Content-Type: application/json` | Required for JSON bodies | No implicit form coercion. |
| `Accept` | Recommended | `application/json` or `text/event-stream`. |
| `X-Request-ID` | Optional input, always present in response | Client-generated correlation ID; server validates length/characters or replaces invalid values. |
| `Idempotency-Key` | Required for task creation and approval decisions | Opaque client key, 16–128 visible ASCII characters; scoped to principal + endpoint + operation and retained for at least 24 hours. Same key + same canonical body returns the original result; same key + different body returns 409. |

The server returns the effective `X-Request-ID` on every response. Do not place credentials, raw prompts or personal data in request IDs or idempotency keys.

### Success envelope

All landing JSON responses use:

```json
{
  "data": {},
  "meta": {
    "api_version": "1.0",
    "request_id": "req_01J...",
    "served_at": "2026-12-15T04:00:00Z"
  }
}
```

List responses put pagination/cursor data inside `data`; do not add a second top-level envelope. A successful delete/cancel with no representation may return HTTP 204. SSE responses use the event framing defined in Section 7, not this envelope.

### Error envelope

```json
{
  "error": {
    "code": "VALIDATION_FAILED",
    "message": "The request could not be validated.",
    "retryable": false,
    "field_errors": [{"path": "message", "code": "too_long", "message": "Maximum length is 12000 characters."}]
  },
  "meta": {
    "api_version": "1.0",
    "request_id": "req_01J...",
    "served_at": "2026-12-15T04:00:00Z"
  }
}
```

Never include stack traces, SQL, provider responses, secrets, raw authorization headers, hidden prompts or protected-resource existence in error details.

### Stable error codes

| HTTP | Code | Meaning | Client behavior |
|---:|---|---|---|
| 400 | `BAD_REQUEST` | Malformed request or unsupported query combination | Correct request; do not retry unchanged |
| 401 | `AUTHENTICATION_REQUIRED` | Missing, invalid, expired or revoked session | Re-authenticate or create a new guest session |
| 403 | `PERMISSION_DENIED` | Authenticated actor lacks required permission | Do not retry with broader client-supplied authority |
| 404 | `NOT_FOUND` | Resource absent or not visible to this actor | Treat as unavailable without probing ownership |
| 409 | `STATE_CONFLICT` | Invalid transition, stale plan revision or idempotency conflict | Refresh authoritative snapshot |
| 413 | `PAYLOAD_TOO_LARGE` | Request exceeds configured size limit | Reduce payload |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Unsupported content type | Send declared JSON media type |
| 422 | `VALIDATION_FAILED` | Schema/field validation failed | Display safe field errors |
| 429 | `RATE_LIMITED` | Principal/guest quota exceeded | Honor `Retry-After`; bounded retry |
| 500 | `INTERNAL_ERROR` | Unexpected server failure | Show request ID; no automatic side-effect retry |
| 502 | `UPSTREAM_FAILURE` | Provider or downstream dependency failed | Use explicit degraded mode if permitted |
| 503 | `CAPABILITY_UNAVAILABLE` | Service/capability temporarily unavailable | Show unavailable state |
| 504 | `OPERATION_TIMEOUT` | Deadline exceeded; side-effect outcome may be unknown | Fetch task snapshot and reconcile before retry |

## 3. Session and identity endpoints

### `POST /sessions/guest`

Creates a restricted anonymous session. No master credential, account creation, email/phone, or account-conversion operation is permitted here.

Request:
```json
{"locale": "en-IN", "timezone": "Asia/Kolkata"}
```
Response data:
```json
{
  "session": {
    "session_id": "UUID",
    "kind": "guest",
    "access_tier": "guest",
    "expires_at": "2026-12-15T05:00:00Z",
    "policy_version": "guest-v1"
  },
  "access_token": "<opaque short-lived bearer credential>",
  "token_type": "bearer"
}
```

The credential is opaque, high entropy, server-verifiable and never a principal token. The server stores only a verifier/hash, applies configurable idle and absolute expiry, and can revoke the session. Initial policy baseline: guest sessions have no private memory, no principal-owned retrieval, no side-effecting capability, and no cross-session conversation continuity. Public capability discovery and explicitly public informational responses may be allowed. Guest task/conversation data is ephemeral and expires with the guest session. Exact quota values are deployment configuration, not client assumptions.

### `GET /session`

Returns the server-resolved actor:
```json
{"actor": {"kind": "principal", "access_tier": "authenticated", "principal_id": "opaque-id", "display_name": "..."}, "policy_version": "principal-v1"}
```
For a guest, `kind` is `guest`, `principal_id` is absent and `access_tier` is `guest`. Never trust a client-supplied actor, owner ID, role or access tier.

Authenticated principal credentials continue to use the existing principal-token system. Existing `/api/v1/auth/principals` provisioning remains master-credential-only; this contract does not turn it into public signup. Account conversion is out of scope.

## 4. Conversation endpoints

### `POST /conversations`

Creates a landing conversation. Request: `{ "title": "optional, max 120 chars" }`. Response data is a `Conversation` object. Server assigns actor ownership and opaque UUID.

### `GET /conversations/{conversation_id}`

Returns conversation metadata and paginated visible messages. The server enforces actor ownership on every read. Message roles exposed to the client are `user` and `assistant`; internal system/developer prompts and hidden reasoning are never returned.

Conversation shape:
```json
{
  "conversation_id": "UUID",
  "status": "active",
  "title": "Project planning",
  "created_at": "RFC3339",
  "updated_at": "RFC3339",
  "last_task_id": "UUID or null",
  "messages": [{
    "message_id": "UUID",
    "role": "user",
    "content": "Help me plan this.",
    "created_at": "RFC3339"
  }],
  "next_cursor": null
}
```

Message content is plain text in v1. Attachments, arbitrary HTML, client-selected owner IDs and client-authored assistant messages are not part of this contract.

## 5. Task endpoints

### `POST /conversations/{conversation_id}/tasks`

Creates and admits a user task. Requires `Idempotency-Key`.

Request:
```json
{
  "message": "Prepare a project plan from my authorized workspace context.",
  "execution_preference": "execute_allowed",
  "client_context": {"locale": "en-IN", "timezone": "Asia/Kolkata"}
}
```

- `message`: required, trimmed, 1–12,000 Unicode characters.
- `execution_preference`: `suggest_only` or `execute_allowed`; a preference never grants permission.
- `client_context`: optional allowlisted presentation hints only; never identity, ownership or policy claims.

Response data contains a `Task` snapshot and `user_message_id`. Admission is not a promise of execution or success. The server validates session, quota, ownership and policy before planning.

### `GET /tasks/{task_id}`

Returns the authoritative task snapshot, plan, safe step summaries, approval requirements and timestamps. The server checks actor ownership at every request.

Task shape:
```json
{
  "task_id": "UUID",
  "conversation_id": "UUID",
  "status": "awaiting_approval",
  "status_version": 4,
  "plan": {
    "plan_revision": 1,
    "summary": "Create a draft and verify it.",
    "steps": [{
      "step_id": "UUID",
      "sequence": 1,
      "capability_id": "creator.draft.create",
      "capability_version": "1.0.0",
      "label": "Create draft",
      "status": "awaiting_approval",
      "risk_tier": "A2",
      "public_arguments": {"title": "Draft title"},
      "result_summary": null
    }]
  },
  "created_at": "RFC3339",
  "updated_at": "RFC3339",
  "completed_at": null
}
```

Only user-actionable plan summaries and redacted public arguments are returned. No chain-of-thought, private context dump, credentials or unrestricted tool payloads.

### `POST /tasks/{task_id}/cancel`

Requests cancellation. Response returns the updated authoritative task snapshot. Cancellation stops future eligible work; it does not claim to roll back already committed side effects. Repeating cancellation is idempotent.

## 6. Approval endpoint

### `POST /tasks/{task_id}/approvals/{approval_id}`

Requires `Idempotency-Key`. Request:
```json
{
  "decision": "approve",
  "plan_revision": 1,
  "acknowledgement": "I approve this exact action."
}
```

`decision` is `approve` or `reject`. The server validates that the approval belongs to the actor and task, is pending and unexpired, and matches the exact immutable plan revision, capability version, canonical argument digest, target and declared effect. Any plan or argument change invalidates the approval. An approval is one-time and cannot be replayed. The acknowledgement is an explicit UI confirmation string, not an authentication factor. A3 actions may require a separately defined step-up authentication contract before execution; no step-up mechanism is assumed here.

Response returns updated task snapshot and approval outcome. Approval authorizes only the bound operation, not later or similar operations.

## 7. Task events and replay

### `GET /tasks/{task_id}/events?after_sequence={n}&limit={n}`

Returns ordered events after the cursor:
```json
{"events": [/* EventEnvelope */], "next_sequence": 12, "has_more": false}
```
Sequence numbers are monotonically increasing per task, start at 1, and are never reused. The endpoint is the deterministic recovery path after reconnect.

### `GET /tasks/{task_id}/events/stream?after_sequence={n}`

Returns `text/event-stream`. Use fetch streaming (not native EventSource as the required bearer header cannot be reliably supplied by EventSource). Each frame:
```
id: 12
event: task.step.completed
data: {"event_id":"UUID","event_version":1,"task_id":"UUID","conversation_id":"UUID","sequence":12,"occurred_at":"RFC3339","type":"task.step.completed","payload":{"step_id":"UUID","status":"succeeded","summary":"Draft saved."}}

```

- `id` equals `sequence`; reconnect from the last fully processed sequence.
- Heartbeats are comments and are not domain events.
- Server emits events in sequence order; clients deduplicate by `event_id` and ignore already applied sequences.
- Stream is a projection, never the source of truth. On a gap, reconnect, malformed event or terminal uncertainty, fetch the task snapshot and replay from its cursor.
- No secrets, private prompts, raw retrieved documents, model reasoning or sensitive tool arguments in event payloads.
- Stream closure does not cancel the task.

## 8. Event type and payload catalogue

The following payload fields are required unless marked optional. Every payload is scoped to the event envelope's task and conversation; IDs must match that task's authoritative snapshot.

| Event type | Required payload | Meaning |
|---|---|---|
| `task.accepted` | `status_version`, `accepted_at` | Task admission persisted |
| `task.plan.proposed` | `plan_revision`, `summary`, `step_count` | User-visible plan revision is available |
| `task.approval.required` | `approval_id`, `step_id`, `plan_revision`, `capability_id`, `effect_summary`, `risk_tier`, `expires_at` | Exact step awaits approval |
| `task.approval.decided` | `approval_id`, `decision`, `status` | Approval was accepted/rejected/invalidated |
| `task.step.started` | `step_id`, `sequence`, `label` | Step execution began |
| `task.step.progress` | `step_id`, `message`; optional `progress_percent` | Safe progress update; percent is advisory |
| `task.step.completed` | `step_id`, `status=succeeded`, `summary`, `evidence[]` | Adapter result verified |
| `task.step.failed` | `step_id`, `status=failed`, `code`, `summary`, `retryable` | Step failed with safe classification |
| `task.step.reconciling` | `step_id`, `reason_code` | Side-effect outcome is unknown and being reconciled |
| `task.verification.completed` | `step_id`, `status`, `summary` | Authoritative verification completed |
| `task.completed` | `status_version`, `summary` | All required steps verified successful |
| `task.partially_completed` | `status_version`, `summary`, `completed_steps`, `blocked_steps` | Some verified work completed; required work remains |
| `task.failed` | `status_version`, `code`, `summary` | Task cannot safely continue |
| `task.cancelled` | `status_version`, `completed_side_effects` | Cancellation completed; committed effects remain |
| `task.rejected` | `status_version`, `code`, `summary` | Admission or policy rejected the task |
| `task.degraded` | `mode`, `reason_code`, `user_message` | A declared lower-assurance mode is active |

No event contains chain-of-thought, hidden prompts, raw retrieval chunks, access tokens, raw capability arguments or sensitive provider payloads. `progress_percent` must not imply a guaranteed completion estimate.

## 8. Capability discovery

### `GET /capabilities`

Returns only capabilities visible to the current actor after server-side filtering. See `CAPABILITY_AND_POLICY_CONTRACTS.md`. A hidden or unavailable capability must not be exposed as executable merely because the browser knows its identifier.

## 9. Task status and transition contract

Task status enum: `accepted`, `planning`, `awaiting_approval`, `executing`, `verifying`, `completed`, `partially_completed`, `failed`, `cancelled`, `rejected`.

Step status enum: `pending`, `ready`, `awaiting_approval`, `running`, `reconciling`, `succeeded`, `failed`, `blocked`, `skipped`, `cancelled`.

Terminal task states: `completed`, `partially_completed`, `failed`, `cancelled`, `rejected`. A task may enter `partially_completed` only when at least one step has verified success and at least one required step did not complete. A model response alone cannot mark a task completed. Illegal transitions return 409 `STATE_CONFLICT`.

## 10. Limits and compatibility

- Request message maximum: 12,000 characters; effective byte limits remain subject to existing middleware/configuration.
- Page size default 50, maximum 100.
- Event replay page default 100, maximum 500.
- A task plan contains at most 20 steps in v1; each capability has its own tighter input bounds and timeout.
- Client retries are bounded. Task creation and approval require idempotency keys. A timeout after a side effect requires snapshot/reconciliation before resubmission.
- Unknown additive response fields are ignored. Unknown status/event/capability versions trigger safe refresh/degraded handling, never permissive execution.
