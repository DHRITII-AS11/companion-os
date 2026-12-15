# AI Intelligence — Gap Analysis

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Priority gaps

| Priority | Gap | Current evidence | Required direction | Phase 1 dependency |
|---|---|---|---|---|
| P0 | Shared intelligence API contract not consolidated | Kernel chat, mission endpoints, agent runtime and domain-specific model calls are separate paths | Define one versioned gateway contract and preserve domain API compatibility | Yes |
| P0 | No provider-agnostic model router | `llm.py` reads one API key/base URL/model | Add provider adapter interface, capability metadata, policy routing and explicit fallback rules without exposing credentials | Yes |
| P0 | No central model-call policy/telemetry contract | Calls are distributed across application services | Centralise request IDs, latency, outcome, model alias, token usage when available, error classification and redaction | Yes |
| P0 | AI-specific prompt-injection and untrusted-context policy not independently tested | Chat prompt states retrieved material is untrusted; no dedicated adversarial acceptance suite was located in the inspected test set | Add adversarial tests for user, memory, document and tool-result instruction injection; enforce tool authorization outside model | Yes |
| P1 | Streaming not established for kernel chat | Inspected kernel route is synchronous REST | Define transport/events and cancellation/backpressure semantics with Chat 00 and frontend owners | Yes |
| P1 | RAG quality not measured | BM25 and optional local embeddings exist; no measured retrieval benchmark inspected | Build a labelled evaluation corpus and report Recall@K, Precision@K, MRR, groundedness and latency | Yes |
| P1 | Semantic index is process-local and optional | Embedding cache is in-memory; model loads local-only from configured path | Decide supported deployment profile, model lifecycle, index persistence/versioning and rebuild policy | Yes |
| P1 | Memory lifecycle semantics are basic | Persistent records, deduplication and retrieval exist | Define memory extraction, user confirmation/consent, expiry, correction, provenance and deletion propagation | Yes |
| P1 | Agent runtime surfaces are fragmented | Legacy missions and registered-tool agent plans coexist | Establish one orchestration contract, capability registry and execution state model; avoid duplicating either runtime | Yes |
| P1 | Long-running orchestration is not established as a general service | Local workflow and agent-plan checkpoint logic exist, but no general queue/worker service was evidenced in this audit | Define durable worker, leases, retries, cancellation, idempotency, event log and recovery requirements | Yes |
| P2 | Model capability and task suitability policy is absent | One model configured for general completion and vision calls | Define capability-based routing for text, vision, structured output and future speech; provider selection remains policy-controlled | Later |
| P2 | Formal evaluation/observability maturity is incomplete | CI runs broad tests; no model evaluation gate or AI-specific SLO report was inspected | Add offline regression suites and monitored production metrics | Later |

## Architectural principles

1. Extend `backend/app/llm.py`; do not create a second model client.
2. Keep the 3D Companion, voice and mobile clients independent of model vendor APIs.
3. Enforce principal ownership and tool permission in backend code, never in model instructions alone.
4. Treat prompts, memories, documents, retrieved chunks and tool outputs as untrusted input.
5. Require explicit approval for consequential writes; make write operations idempotent and auditable.
6. Keep deterministic fallback clearly labelled and never represent it as model-generated intelligence.
7. Preserve existing domain APIs while migrating clients incrementally to the shared gateway.
8. Do not claim an agent completed external work merely because a local artifact or plan reached a completed state.

## Open architecture decisions for Chat 00

- Canonical Intelligence Gateway request/response schema and versioning.
- Streaming transport and event schema.
- Conversation/session ownership and lifecycle.
- Shared context envelope and provenance format.
- Model routing policy and approved provider list.
- Agent execution ownership: reuse and converge legacy missions and `agent_runtime`.
- Memory write/forget/consent contract.
- RAG citation and document-access contract.
- Cross-workstream boundaries with frontend, voice, mobile and platform security.

## Non-goals for Phase 1

- Replacing the 3D avatar or frontend interaction design.
- Building a separate landing-page-only AI service.
- Adding arbitrary shell, unrestricted network or unapproved account operations to agents.
- Declaring production readiness without deployed-provider tests, security assessment and measured evaluation.
