# WS-03 Status and Ownership

**Owner:** Chat 03 — AI Intelligence and Agent Orchestration Engineering Workstream  
**Phase 0:** COMPLETE — FORMALLY ACCEPTED by Chat 00  
**Phase 1:** CHAT 03 IMPLEMENTATION SUBSTANTIALLY COMPLETE — cross-workstream runtime wiring and final acceptance remain open  
**Phase 2:** COMPLETE — shared technical contracts v1.0.0 frozen  
**Phase 3:** COMPLETE — component ownership and repository mapping recorded  
**Phase 4:** IMPLEMENTATION PRIMITIVES COMPLETE — runtime bindings, task-worker wiring and independent acceptance remain open  
**Branch:** `feat/landing-ws03-intelligence-gateway`  
**PR:** #44 (draft, open, unmerged)

## Phase 4 evidence

- Added `backend/app/landing/orchestration/agents.py`: bounded dependency-aware multi-agent coordinator with trusted agent descriptors and injected catalog, policy, approval, runner and checkpoint interfaces.
- Supports sequential dependencies and parallel execution of independent ready steps (configurable maximum 4).
- Enforces agent identity/version, bounded plan/input/output, server-side policy, A2 approval, A3 step-up plus approval, and A4 denial.
- Implements bounded retries only for explicitly retryable results; unknown exceptions are not retried.
- Requires verified outputs before marking a step complete; isolates dependency outputs; detects conflicting shared-state patches without silently overwriting.
- Implements cancellation checks and mandatory checkpoint callbacks before execution, after each wave and at finalization.
- Tests: `backend/tests/test_landing_agent_orchestration.py`.
- Full implementation details and limitations: `docs/landing/WS03_PHASE4_AGENT_ORCHESTRATION.md`.
- The coordinator is not yet wired to `_process_task`: canonical agent catalog/runtime/policy/approval implementations and Chat 00 composition integration are not supplied. Existing landing API remains suggestion-only; no claim of live agent execution.

## Ownership and integration boundaries

Chat 03 owns `backend/app/landing/intelligence/**`, `backend/app/landing/orchestration/**`, WS-03 regression tests and WS-03 docs. Chat 00 owns central composition/lifespan, shared runtime and global capability policy; Chat 06 owns guest identity/session; Chat 02 UI; Chat 01 3D; Chat 04 voice; Chat 05 capability cards; Chat 07 independent integration QA/release verification.

Phase 0 acceptance is recorded on PR #41. Phase 2 contracts remain frozen at v1.0.0. Phase 3 ownership is recorded in `WS03_PHASE3_OWNERSHIP.md`. Final approvals remain deferred until all workstreams finish implementation. No merge or deployment is authorized.


## Phase 5 evidence

**Status:** WS-03 implementation primitives complete; canonical runtime and module-owner bindings remain open.

- Added `backend/app/landing/orchestration/tools.py`: actor-filtered facade over the existing canonical capability catalogue, typed metadata projection, bounded JSON-schema validation and guarded execution pipeline.
- The tool descriptor includes identity/version, description, input/output schemas, permission requirements, execution environment, timeout, rate limits, availability, risk classification and module owner.
- Execution validates schema, checks permissions, applies injected rate limiting, denies A4, requires audit availability, delegates through the existing capability service (including A2/A3 approval and A3 step-up), validates results and writes metadata-only audit evidence.
- Post-execution audit failure has a distinct non-retry signal because the side effect may already have completed.
- Added `backend/app/landing/orchestration/mcp.py`: allowlisted MCP Streamable HTTP client, initialize/session lifecycle, bearer-token provider, bounded tool/resource/prompt discovery, resource/prompt policy checks, guest denial and canonical tool binding.
- MCP tool calls route through `ToolExecutionPipeline`; the internal executor dispatch hook checks the exact configured server/tool/canonical capability binding before sending `tools/call`.
- No arbitrary endpoint, stdio process, unrestricted server, guest MCP, duplicate registry or alternate executor is introduced.
- Added `backend/tests/test_landing_tool_mcp.py` and `docs/landing/WS03_PHASE5_TOOL_MCP_INTEGRATION.md`.
- Production registry metadata, policy, rate limiter, audit sink, canonical executor/sandbox, MCP server config/auth provider and module-specific adapters must be injected by Chat 00/runtime owner and existing module owners. Until then, live tool/MCP execution remains unavailable/fail-closed.
- Descriptor timeout is metadata for the canonical executor to enforce; MCP HTTP calls have their own bounded transport timeout. No claim of hard timeout enforcement for arbitrary in-process tools.
- Exact-head push and PR CI are required before Phase 5 validation can be marked CI-green. Independent cross-workstream QA and final approvals remain deferred.


## Phase 6 evidence

**Status:** WS-03-owned presentation/signal primitives implemented; contract and cross-workstream runtime integration pending.

- Existing authenticated API already follows frozen v1.0.0 `/api/v1/landing` conventions. Message admission is combined with task creation at `POST /conversations/{id}/tasks`; SSE replay is `GET /tasks/{id}/events`. No duplicate `/api/v1/intelligence` routes or standalone message route were added.
- Posted a contract-coordination request on PR #44 for Chat 00 to confirm the existing routes/envelope, event semantics, canonical registry adapter and Chat 05 card signal schema before API changes.
- Added `backend/app/landing/orchestration/presentation.py`: backend task status -> frozen v1 CompanionState projection, trusted voice-state overlay interface, purpose-bound advisory intent classifier and dynamic card signals from actor-filtered canonical ToolRegistry descriptors only.
- Card recommendations are limited to A0/A1; A2/A3/A4 restrictions are surfaced. Verified demonstrations remain empty until the canonical metadata contract defines them. Model intent cannot invent capabilities or authorize execution.
- Added `public_task_event` in `orchestration/store.py`; SSE now serializes only an explicit allowlisted public event projection, preserving event ID/version, task/conversation IDs, sequence, timestamp, type and safe payload. Unknown event types and sensitive payload fields are not exposed.
- Added `backend/tests/test_landing_presentation.py` and `backend/tests/test_landing_public_events.py`.
- Added `docs/landing/WS03_PHASE6_LANDING_INTELLIGENCE_INTEGRATION.md`.
- No API route registration, composition-root, UI, voice, or capability-card rendering changes. Chat 00, Chat 02, Chat 04, Chat 05 and Chat 07 dependencies remain explicit.
- Final approvals remain deferred; no merge/deployment is authorized.


## Phase 7 evidence

**Status:** WS-03 authentication-aware policy primitives and security regression coverage implemented; guest trial remains disabled pending Chat 06 integration.

- Added `backend/app/landing/intelligence/access.py`: typed server-resolved actor classes for anonymous visitor, guest trial user, authenticated user, workspace member and administrator; role/context validation; fail-closed feature policy; explicit-consent guest transition manifest that excludes temporary/sensitive state and never carries guest permissions.
- Guest trial is disabled by default. Anonymous/guest model budgets are zero; tools, agents, uploads, external integrations and memory retention are denied. No client-supplied identity or quota is trusted.
- Added `backend/app/landing/intelligence/usage.py`: provider-originated typed usage observations for input/output/cached tokens, model/provider, latency and tool/agent cost; actor binding, validation, per-session aggregation protocol and server-side preflight quotas.
- Added `backend/tests/test_landing_access_policy.py`: actor-class validation, guest deny policy, guest-to-user consent filtering, trusted usage validation/accounting, all-route auth dependency, missing/malformed/expired/legacy-local token denial, and cross-principal conversation/task read/mutate/cancel/SSE denial.
- Replaced the stale composition test that expected the landing route to be absent. It now verifies the WS-03 router is importable and, if Chat 00 has registered it in the current checkout, that unauthenticated access returns 401.
- Detailed limitations and Chat 06 handoff: `docs/landing/WS03_PHASE7_GUEST_AUTH_INTELLIGENCE.md`.
- Live guest trial remains disabled until Chat 06 supplies its trusted resolver. Provider token/cost accounting remains unbound because the shared LLM adapter does not expose trusted usage metadata and no durable UsageStore is injected.
- No changes to `backend/app/main.py`, guest auth issuance, migrations, or other workstream paths. PR remains draft/open/unmerged; approvals deferred.
