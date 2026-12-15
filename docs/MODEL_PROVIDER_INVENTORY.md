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
