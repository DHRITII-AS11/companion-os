# WS-03 Phase 6 — Landing Experience Intelligence Integration

**Status:** WS-03-owned presentation and signal primitives implemented. Cross-workstream contract approval and runtime/UI/voice bindings remain open.  
**Contract baseline:** Frozen landing contract v1.0.0.  
**Branch/PR:** `feat/landing-ws03-intelligence-gateway`, PR #44 (draft).

## 1. API contract and Chat 00 coordination

The existing implementation already uses the Phase 2 namespace and envelope: `/api/v1/landing`. The current router exposes:

| Operation | Existing route | Behavior |
|---|---|---|
| Create conversation | `POST /conversations` | Principal-owned conversation |
| Read conversation | `GET /conversations/{conversation_id}` | Owner-scoped, cursor-paginated messages |
| Submit user message/task | `POST /conversations/{conversation_id}/tasks` | Message admission and durable task creation are one operation |
| Read task | `GET /tasks/{task_id}` | Owner-scoped task snapshot |
| Cancel task | `POST /tasks/{task_id}/cancel` | Compare-and-swap cancellation |
| Stream progress | `GET /tasks/{task_id}/events` | Authenticated SSE with sequence replay cursor |
| Discover capabilities | `GET /capabilities` | Fail-closed empty until canonical registry/policy binding |

No duplicate `/api/v1/intelligence` namespace or separate message-post route is added. Doing so would duplicate an existing contract and violate the frozen namespace decision. A dedicated message endpoint, if required by UI composition, needs Chat 00 approval and a versioned contract change.

A Phase 6 contract-coordination request was posted to PR #44. It asks Chat 00 to confirm the existing routes/envelope, SSE/event semantics, canonical registry composition adapter and Chat 05 signal payload. Until that response is recorded, no API path, route registration, central composition or cross-workstream ownership is changed.

## 2. Shared CompanionState projection

Implementation: `backend/app/landing/orchestration/presentation.py`.

- `derive_companion_state` projects persisted backend task status into the frozen v1 presentation vocabulary: `idle`, `listening`, `planning`, `working`, `awaiting_approval`, `speaking`, `degraded`, `error`.
- `accepted/planning` map to planning; `executing/verifying` to working; approval to awaiting_approval; partial completion to degraded; failure/rejection to error; completed/cancelled to idle.
- The task's authoritative status and status_version remain separately exposed. Presentation state does not authorize work or mutate task state.
- Optional `listening` / `speaking` overlays are accepted only as explicit lifecycle values from the trusted voice integration. Chat 03 does not infer audio capture or playback.
- The more granular user-proposed vocabulary (greeting, understanding, thinking, executing, completed, failed, cancelled) is not substituted for frozen v1 values without Chat 00's contract decision. Task status retains the completion/failure/cancellation distinctions.

## 3. SSE event safety

Existing SSE remains the authenticated fetch-streaming architecture with per-task sequence replay. Existing persisted event envelope fields are retained: `event_id`, `event_version`, `task_id`, `conversation_id`, `sequence`, `occurred_at`, `type`, `payload`.

- Added `public_task_event` in `orchestration/store.py`; SSE now emits an explicit public projection rather than serializing arbitrary persisted payloads.
- Only documented task lifecycle event types and allowlisted scalar payload fields cross the stream.
- Unknown event types are not exposed. Unsafe values and unknown payload fields are dropped.
- Internal prompts, chain-of-thought, provider credentials, exception strings, raw tool results and arbitrary model payloads are not part of the public projection.
- Existing accepted/progress/completion/degraded/failure/cancellation event names remain intact. New event categories such as `response.delta`, `agent.progress`, `tool.started`, `approval.granted` or `voice.started` are not emitted until their owning runtime exists and Chat 00 approves the event contract. No fake progress events are generated.

## 4. Dynamic card intelligence signals

Implementation: `build_dynamic_card_signals` in `orchestration/presentation.py`.

Returns a UI-neutral payload containing:
- advisory user intent and confidence;
- relevant capabilities from the actor-filtered canonical tool registry;
- recommended next actions limited to A0/A1 descriptors;
- current presentation/task execution state;
- capability restrictions for A2/A3/A4;
- available demonstrations (currently empty because the canonical descriptor contract has no verified demonstration metadata);
- a bounded suggested follow-up.

Intent classification uses the existing purpose-bound `intent_classification` adapter. Model output is advisory only. If classification fails, the helper returns a generic intent fallback; it does not invent tools or capabilities.

Capability candidates are obtained only through `ToolRegistry.list_available(actor_id)`, which is a read-only facade over the canonical catalogue. A2/A3/A4 items are never recommended as immediately executable actions. A4 is explicitly marked never executable. No separate catalogue or client-provided capability list is accepted.

The helper is not yet exposed as a new API endpoint. That endpoint and the exact Chat 05 UI payload must be agreed with Chat 00 and Chat 05 before wiring into the landing router.

## 5. Tests

Added:
- `backend/tests/test_landing_presentation.py`: task-to-state mapping, trusted voice overlays, malformed snapshots, canonical capability filtering, risk-based recommendations/restrictions, model fallback and actor requirements.
- `backend/tests/test_landing_public_events.py`: stable public event envelope, payload allowlist, unknown event rejection and secret/prompt/reasoning redaction.

Existing conversation/task API tests continue to cover principal isolation, idempotency, cursor pagination, cancellation and SSE replay.

## 6. Explicit integration dependencies

1. **Chat 00:** confirm route/envelope/event contract; inject canonical registry and policy adapter; decide if any new signal endpoint is needed; own router registration and app composition.
2. **Chat 05:** confirm card signal schema and rendering consumption; UI remains outside WS-03.
3. **Chat 04:** provide authenticated/verified voice lifecycle state source for listening/speaking overlays.
4. **Chat 02:** consume the existing authenticated conversation/task/SSE contract and agreed card signal transport.
5. **Chat 07:** independently validate end-to-end state/event/API behavior after cross-workstream bindings are supplied.

No central composition, frontend, voice implementation, capability-card rendering or module business logic is changed by WS-03.

**Phase 6 decision:** The WS-03 presentation state mapper, safe public event projection and canonical-registry-backed card signal builder are implemented. Unified live landing integration is not claimed until Chat 00 confirms the contract and the Chat 02/04/05/runtime bindings are available. Final approvals, merge and deployment remain deferred.
