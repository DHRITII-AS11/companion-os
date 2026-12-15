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


## Phase 8 evidence

**Status:** Text-language and modality policy seams implemented; voice/media runtime remains Chat 04-owned.

- Added conservative English/Hindi script identification and explicit Hinglish preference preservation.
- Added bounded text input and actor modality allowlists. Audio/video are not enabled by the default policy.
- No STT, TTS, VAD, microphone, audio transport or media retention implementation is claimed.
- Evidence: `backend/app/landing/intelligence/multimodal.py`, `backend/tests/test_landing_intelligence_quality.py`, `docs/landing/WS03_PHASE8_MULTILINGUAL_MULTIMODAL.md`.

## Phase 9 evidence

**Status:** Evidence-verification primitive implemented; production completion wiring remains pending canonical executor evidence.

- Model prose and agent claims cannot satisfy completion requirements.
- Evidence must be authoritative and bound to the resolved actor and task.
- Unsupported and partially evidenced outcomes remain unverified.
- Evidence: `backend/app/landing/intelligence/verification.py` and quality regression tests.

## Phase 10 evidence

**Status:** WS-03-owned context guardrails implemented; platform-wide security acceptance remains open.

- Untrusted user/retrieval/web/tool/model context is classified, bounded and deduplicated.
- Actor/resource scope helper rejects cross-principal access.
- Existing owner-filtered retrieval, principal auth, fail-closed guest policy and allowlisted public SSE projection remain in force.
- Evidence: `backend/app/landing/intelligence/guardrails.py` and quality regression tests.
- Chat 00, Chat 06 and Chat 07 security/integration dependencies remain open; no penetration-test certification is claimed.

## Phase 11 evidence

**Status:** Deterministic evaluation metrics implemented; production telemetry and benchmark corpus remain pending.

- Reports coverage, capability accuracy, groundedness, adversarial denial, latency and aggregate token counts.
- Evaluation report explicitly requires human review and does not retain raw prompt/context content.
- Evidence: `backend/app/landing/intelligence/evals.py` and quality regression tests.

## Phase 12 evidence

**Status:** Advanced capability readiness assessment documented; no unjustified training or inference runtime introduced.

- Fine-tuning, LoRA, RLHF, distillation, quantized serving, PagedAttention, continuous batching, speculative decoding, graph RAG and long-running autonomy are deferred/not applicable pending data, infrastructure, evaluation and reliability prerequisites.
- Evidence: `docs/landing/WS03_PHASE12_ADVANCED_CAPABILITIES.md`.

## Phase 13 evidence

**Status:** WS-03 regression coverage expanded; exact-head CI and independent acceptance remain required.

- Added focused tests for multilingual handling, modality restrictions, authoritative verification, untrusted context limits, actor scope and evaluation metrics.
- Exact-head push and PR workflows are currently running; no green result is claimed yet.
- Full E2E and security acceptance remain dependent on Chat 00/02/04/05/06/07 integration.

## Phase 14 evidence

**Status:** Workstream handover and dependency register documented.

- Evidence: `docs/landing/WS03_PHASE14_HANDOVER.md`.
- Cross-workstream runtime wiring, independent QA and formal Chat 00 acceptance remain deferred until all implementation workstreams finish.


## Implementation hardening update — 2026-12-15

The following WS-03-owned runtime integrations were added after the initial Phase 8–14 checkpoint:

- **Phase 8:** synthesize_response now normalizes and identifies incoming text language before retrieval/model invocation. Language and detection source are passed as bounded metadata to the existing model adapter. Audio/video remain disabled by default and Chat 04 still owns speech/media runtime.
- **Phase 9:** AgentRunResult now carries structured evidence. AgentOrchestrator does not accept its legacy boolean verified claim as proof; it calls verify_task_outcome and requires authoritative evidence matching the exact actor, task and agent_step:<step_id> outcome. Malformed evidence contracts fail closed. Regression tests cover foreign-principal evidence and matching authoritative evidence.
- **Phase 10:** The live gateway now passes user text and retrieved excerpts through the bounded untrusted-context builder before constructing the model payload. User text is labelled as untrusted input; retrieved excerpts are labelled as untrusted evidence. Malformed retrieval envelopes are dropped while the separately bounded user request is retained. Guardrail configuration and payload types are validated strictly.
- **Phase 11:** Evaluation inputs now reject duplicate IDs, unknown observations, boolean-as-integer metric values, invalid metric types and negative measurements. Metrics remain deterministic and human-review-gated; production token/cost telemetry still requires trusted provider metadata and the platform UsageStore.
- **Phase 13:** Added regression coverage for the actual gateway language/context boundary, malformed evidence, agent outcome evidence, duplicate evaluation IDs, and invalid metric values.

### Exact-head validation

- Latest implementation commit: edf1d5a26e385c4f475d5d514dcb4cf9a1457758.
- Push workflow run is queued; exact-head push and pull-request CI have not yet completed. Earlier-head results are not accepted as validation for this commit.
- Do not mark the full 14-phase program accepted or production-ready based on these WS-03 changes alone.

### Remaining hard dependencies (not safe for Chat 03 to fabricate)

- Chat 00 must register the router, invoke startup recovery, and inject canonical registry, policy, approval, audit, executor, UsageStore and shared runtime bindings.
- Chat 06 must supply the trusted guest identity/session resolver and transition contract; guest trial remains disabled.
- Chat 04 must supply trusted voice/transcription lifecycle contracts; no audio pipeline is claimed.
- Chat 05 and Chat 02 must consume the agreed card signals and landing API/SSE contracts.
- Existing module owners must provide their canonical capability adapters and service contracts before live tools/MCP can be enabled.
- Chat 07 must independently run cross-workstream E2E and security acceptance after integration.

No shared ownership paths were changed. No approvals, merge, deployment or release actions were performed.
