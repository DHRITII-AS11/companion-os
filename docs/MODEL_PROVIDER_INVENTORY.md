# Model Provider Inventory

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Existing provider integration

### Adapter

File: `backend/app/llm.py`

Observed behaviour:
- `model_is_configured()` requires non-empty `AI_API_KEY`, `AI_MODEL` and `AI_BASE_URL`.
- `complete_json()` sends an OpenAI-compatible chat-completions request with JSON-object response format.
- `complete_vision_json()` sends image data as base64 data URLs through the same chat-completions endpoint.
- Remote endpoints must use HTTPS; HTTP is allowed only for loopback development hosts.
- Requests use explicit connect/overall timeouts and disable redirects.
- Provider exceptions are normalised to `ModelProviderError`; API keys are not intentionally included in error messages.
- Model output is parsed as JSON and checked to be an object; application callers perform their own field validation.

### Configuration

File: `backend/app/config.py`

| Setting | Purpose |
|---|---|
| `AI_API_KEY` | Server-side provider credential |
| `AI_BASE_URL` | OpenAI-compatible API base URL |
| `AI_MODEL` | Configured model identifier |
| `AI_TRANSCRIPTION_MODEL` | Separate transcription model setting |
| `COMPANION_EMBEDDING_MODEL` | Optional local embedding model path/name, read by knowledge retrieval code |

No actual configured values or secrets were inspected.

## Provider inventory result

| Provider capability | Repository evidence | Status |
|---|---|---|
| OpenAI-compatible chat completion | `complete_json` | Implemented |
| Structured JSON output | JSON-object response format + caller validation | Implemented with provider-dependent support |
| Vision | `complete_vision_json` | Implemented through compatible endpoint |
| Transcription | Configuration field exists | Adapter/runtime wiring not established by this audit |
| Multi-provider selection | No provider registry/router in inspected adapter | Not established |
| Automatic provider failover | No policy/fallback chain in inspected adapter | Not established |
| Streaming | No streaming method in inspected adapter | Not established |
| Token accounting | No common usage accounting contract observed | Not established |
| Cost controls/budgets | No central request budget in inspected adapter | Not established |
| Model health/circuit breaker | No shared health policy observed | Not established |
| Provider-specific native tool calls | No common tool-call adapter observed | Not established |

## Security and reliability observations

- Credentials are read server-side from environment-backed settings.
- Remote model endpoints are restricted to HTTPS by the adapter.
- Redirects are disabled for model requests.
- Timeout and response shape checks exist.
- Application code should continue to avoid returning raw provider response bodies or credentials to clients.
- A compatible base URL is not proof that a provider implements every requested feature (JSON mode, vision, limits or usage metadata).

## Phase 1 recommendation

Define a small internal adapter protocol around the existing adapter. Include explicit capability declarations and a single central policy decision. Preserve current `complete_json` and `complete_vision_json` call sites through compatibility wrappers during migration. Do not introduce automatic fallback until retryability, data residency, privacy, model suitability and user-visible failure semantics are approved by Chat 00.

No provider credentials, paid requests, or live provider tests were used in this audit.


## Chat 00 architecture decision — approved (2026-12-15)

**Decision source:** Chat 00 formal Phase 0 architecture decision recorded in PR #41 comment 7724188966, reviewing audit head `86898d7b041765b32c849bf0e72ff09a4ac1806f`. The decision is authoritative for Chat 03 Phase 1 planning; it does not authorize merge, deployment, or runtime implementation in Phase 0.

### Gateway and model integration
- One backend-owned, versioned Intelligence Gateway is the canonical entry point for landing Companion intelligence. It is an application boundary, not another model client or autonomous runtime.
- Reuse `backend/app/llm.py` behind a small adapter protocol. Preserve existing kernel/domain API compatibility during incremental migration.
- The gateway owns actor/conversation resolution, validation, correlation, rate/budget policy, redacted telemetry, authorized context assembly/provenance, model policy and adapter invocation, task lifecycle, approval, event projection, result verification, consistent errors and deterministic fallback signalling.
- Clients do not call model vendors directly. Model outputs are untrusted proposal data; backend authorization and execution remain deterministic.
- Automatic provider failover is not approved until privacy, residency, retryability, suitability and failure semantics are specified.

### Orchestration convergence
- `backend/app/agent_runtime.py` is the canonical registered-capability execution and authorization boundary.
- `services.py` legacy mission workflow remains a compatibility/planning surface during migration; it must not remain a second independent tool authorization/execution system.
- Keep the specialist catalogue as canonical agent identity. Migrate mission steps incrementally to typed task/step contracts and registered capability IDs; route all tool execution through registered-tool permission and confirmation checks.
- Preserve legacy API compatibility until parity tests pass. Do not delete or rewrite legacy paths before parity is demonstrated.
- No unrestricted shell, filesystem, network, payment, publishing, or external-account actions are authorized by this decision.

### Memory, retrieval, consent and deletion
- Memory is principal-owned. Guest sessions have no private memory access or durable memory writes.
- Conversation-derived memory extraction is explicit opt-in, visible and revocable; store source provenance, timestamps, category, owner, consent basis and lifecycle state. Support inspect, correct, delete and opt-out. No training or unrelated use. Do not invent a universal retention period before category policy is defined.
- Retrieval must enforce document/resource ownership before retrieval and context assembly. Every result carries source type, stable resource/document ID, chunk ID, owner/access scope, retrieval mode, score, timestamp and available document version/content hash.
- Citations may only reference actor-visible retrieved sources; provenance is not independent claim verification. Retrieved content remains untrusted and cannot change policy, identity, consent or permissions.
- Deletion/revocation immediately removes content from new retrieval, with derived indexes, caches and summaries invalidated or verifiably purged under a documented retention policy. Backups follow documented backup expiry; do not claim instantaneous physical erasure.
- Consent is purpose-specific, explicit, timestamped, actor-attributed, inspectable and revocable. Deletion cascades logically across source and derived records with an auditable result; preserve only minimal required tombstones, not deleted content.
- Voice/audio retention remains governed by Chat 04's separate contract.

### Ownership boundary
Chat 03 owns gateway integration, orchestration, model adapter abstraction/policy integration, intelligence context assembly, memory/retrieval integration and provenance, registered-capability orchestration integration (not global capability policy registry), AI evaluation/security regression tests, and its own documentation/tests.
Chat 03 does not own the 3D renderer/avatar, landing UI or microphone controls, STT/TTS/VAD/audio transport, capability-card presentation, guest identity/authentication core, global contracts/central route registration/protected cross-workstream files, or final integration/release acceptance. Shared schemas/events must be proposed through Chat 00 and coordinated with affected owners.

### Phase 1 branch and baseline
- Approved branch: `feat/landing-ws03-intelligence-gateway`.
- Base: latest accepted Phase 2 contract baseline `docs/landing-phase2-contracts`, contract version `1.0.0`.
- Incorporate later accepted governance changes only as coordinated by Chat 00. Declare dependency PRs explicitly.
- Do not branch from unrelated workstream branches or directly from `main` while the landing contract stack remains unmerged.
