# Landing Frontend State Machine and Transport Contract

**Contract version:** 1.0.0  
**Phase:** 2 — Shared Technical Contracts

## 1. Ownership model

The frontend is a projection of server-owned state. It may hold draft input, scroll position, avatar presentation and last-seen event cursor. It may not invent task transitions, infer permission, mark an operation successful or persist privileged actor data.

Reuse `frontend/src/api.ts` for JSON requests and authenticated headers. Extend that transport with a typed SSE fetch-stream adapter only when implementation begins. Do not use native `EventSource` for authenticated streams because the contract requires bearer authorization headers.

## 2. Top-level UI states

| State | Meaning | Allowed actions |
|---|---|---|
| `bootstrapping` | Resolve existing principal or create/restore guest session | No task submission until actor resolved |
| `ready` | Conversation ready | Compose, discover visible capabilities |
| `submitting` | Task create request in flight | Prevent duplicate submit; reuse idempotency key on retry |
| `planning` | Server accepted task and is planning | Cancel if server says cancellable |
| `streaming` | Task executing or verifying; consume ordered events | Cancel, inspect progress |
| `awaiting_approval` | One or more approvals pending | Show exact action/effect and approve/reject |
| `reconnecting` | Stream lost or sequence gap detected | Fetch snapshot and replay events |
| `degraded` | Safe fallback mode due to unavailable provider/retrieval/capability | Continue only permitted text operations |
| `terminal` | Task completed/partially completed/failed/cancelled/rejected | Inspect result, start a new task |
| `session_expired` | Credential expired/revoked | Re-authenticate or create a new guest session |

## 3. Task-state mapping

Server task statuses map directly to UI states:
- `accepted`, `planning` → `planning`;
- `awaiting_approval` → `awaiting_approval`;
- `executing`, `verifying` → `streaming`;
- `completed`, `partially_completed`, `failed`, `cancelled`, `rejected` → `terminal`.

A capability outage or optional provider absence may add a `degraded` banner without overwriting the authoritative task status. UI state is derived from snapshot + events, not a second independently mutable task status.

## 4. Event reducer

1. Parse and validate the complete event envelope and schema version.
2. Ignore duplicate `event_id` or sequence <= last applied sequence.
3. If sequence is not exactly last sequence + 1, enter `reconnecting`, fetch authoritative snapshot and replay from last contiguous cursor.
4. Apply only recognized event types. Unknown additive payload fields are ignored; unknown event type/version triggers snapshot refresh and safe degraded state.
5. Never apply a terminal event if it conflicts with a newer snapshot `status_version`.
6. Persist cursor only after the corresponding event has been fully validated and applied.
7. On stream close, fetch snapshot if terminal state has not been observed; reconnect while task is nonterminal.
8. Stream disconnect does not cancel the server task.

## 5. Approval UX requirements

Approval card must show:
- action label and purpose;
- target and effect summary;
- risk tier and why approval is required;
- exact plan revision and expiry;
- user-visible fields that will be affected, with sensitive values redacted;
- approve and reject controls with accessible labels.

The browser sends only the approval ID, decision, plan revision and idempotency key. It cannot alter capability ID, arguments, target, actor or policy. If task plan revision changes or approval expires, disable controls and refresh the task snapshot.

## 6. Conversation and task rendering

- User/assistant messages are distinct from task progress events.
- Progress summaries are concise and do not reveal chain-of-thought, hidden prompts, internal scoring or secret tool payloads.
- Each step renders label, state, timestamps where useful, safe summary and verified evidence links.
- Partial completion is visually distinct from full success.
- Unknown side-effect outcome is shown as `reconciling`/pending verification, never as failure or success until authoritative state resolves it.
- Error messages include request ID where useful; do not expose stack traces or protected-resource existence.

## 7. Accessibility and resilience

Keyboard navigation, focus management when approvals appear, screen-reader announcements for meaningful status changes, reduced-motion support, text parity for voice/3D and responsive layout are required. Animation must not be the only signal for progress/error. On refresh, fetch session + conversation/task snapshots before restoring a running UI.

## 8. Transport behavior

- JSON: central API client, request ID, bearer credential, normalized errors, bounded timeout.
- SSE: fetch + ReadableStream parser; bearer header, `after_sequence` cursor, abort signal, bounded exponential reconnect with jitter, no unbounded retry.
- Reconnect sequence: abort stale reader → GET task snapshot → GET missed events from last contiguous cursor → resume stream.
- HTTP 401 clears expired session state and routes through session resolution; 403 preserves session and shows denial; 409 triggers snapshot refresh; 429 honors `Retry-After`; 502/503 enter explicit degraded mode; 504 triggers reconciliation before any retry.
