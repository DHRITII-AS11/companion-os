# AI Intelligence — Current State Audit

**Audit baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5` (2026-12-14)  
**Workstream:** Chat 03 — AI Intelligence and Agent Orchestration  
**Scope:** Repository inspection only; no runtime configuration, credentials, production data, or external provider account was accessed.

## Executive summary

Companion OS already contains a substantial AI-adjacent foundation. Chat 03 must extend and integrate it rather than create a parallel AI backend.

Existing components include a single OpenAI-compatible structured-output adapter, deterministic and model-assisted chat paths, principal-scoped persistent memories, lexical and optional local-embedding retrieval, a document knowledge library, specialist agent definitions, bounded tool registries, mission workflows, and an intelligence hub.

The inspected code does **not** establish a production-grade provider-agnostic model router, general streaming inference gateway, durable distributed agent execution service, independently validated RAG quality, or comprehensive AI-specific prompt-injection defence.

## Existing component inventory

| Concern | Existing source | Observed capability | Audit assessment |
|---|---|---|---|
| Configuration | `backend/app/config.py` | `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`; embedding model is separately selected through `COMPANION_EMBEDDING_MODEL` | Single configured provider endpoint/model |
| Model adapter | `backend/app/llm.py` | OpenAI-compatible `/chat/completions`, JSON-object output, vision JSON, HTTPS requirement except loopback development | Real provider calls when configured; no multi-provider router |
| Chat | `backend/app/main.py`, `backend/app/services.py` | Persistent conversations, bounded history, retrieved memories/workspace/knowledge context, structured model response | Implemented; synchronous REST path |
| Deterministic fallback | `backend/app/services.py` | Intent classifier and local response generation | Explicitly labelled deterministic; not an LLM |
| Memory | `backend/app/models.py`, `backend/app/services.py` | Owner-scoped records, deduplication, importance, tags, lexical ranking, optional semantic blend | Persistent basic memory exists |
| Knowledge/RAG | `backend/app/knowledge_library.py` | PDF/DOCX/TXT/Markdown/CSV ingestion, chunking, BM25, optional local Sentence Transformers embeddings, extractive/model-assisted Q&A | Useful foundation; evaluation and production semantic index are not established |
| Cross-module context | `backend/app/services.py` | Resource retrieval across projects, workspaces, tasks, goals and learning evidence | Lexical matching over a bounded recent resource set |
| Agent catalogue | `backend/app/catalog.py` | Eight named specialists and declared scopes | Existing source of truth |
| Agent tools | `backend/app/agent_tools.py` | Read-only specialist allowlists for legacy mission handler | Bounded local context tools |
| Agent runtime | `backend/app/agent_runtime.py` | Per-specialist tool permissions, plan proposals, confirmation, sequential checkpoints and recovery mechanics | More capable runtime exists; execution is bounded to registered application tools |
| Mission workflow | `backend/app/services.py`, `backend/app/models.py` | Specialist plan generation and persisted workflow steps | Model can create structured artifacts; local completion is not real-world task completion |
| Intelligence hub | `backend/app/intelligence_hub.py` | Cross-module knowledge graph, learning evidence and project telemetry | Existing domain composition; not a replacement for the model gateway |
| Security | `backend/app/security.py`, `backend/app/db.py` | Principal authentication, ORM tenant scoping, tool authorization and confirmation boundaries | Strong baseline controls observed; AI-specific threat coverage incomplete |

## Request flow observed

1. `POST /api/v1/kernel/chat` resolves the authenticated principal.
2. The route loads the requested conversation through the principal-scoped ORM session.
3. It stores the user message and loads a bounded recent history.
4. If the model adapter is configured, `model_chat_reply` retrieves memory, workspace and knowledge context and calls `complete_json`.
5. Otherwise, `make_chat_reply` returns a deterministic local response.
6. The assistant message and metadata are persisted.

The model adapter is shared by other model-assisted application features; replacing it would affect more than the landing-page Companion.

## Explicit limitations

- The configured model adapter selects one configured OpenAI-compatible endpoint and model. No provider selection/fallback abstraction was found in the inspected adapter.
- No streaming chat contract was observed in the inspected kernel route.
- Semantic memory and document retrieval depend on an already-present local embedding model and optional dependency; failures fall back to lexical retrieval.
- The legacy mission path produces structured local artifacts and explicitly does not claim external actions were completed.
- The newer agent runtime is a bounded registered-tool executor, not arbitrary computer-use or unrestricted autonomous execution.
- No measured retrieval benchmark, model quality evaluation dataset, or production inference SLO evidence was inspected.
- Runtime secrets, actual provider availability, deployed environment values, and production telemetry were not inspected.

## Evidence and scope

Files inspected on `main` include:
- `backend/app/llm.py`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/services.py`
- `backend/app/models.py`
- `backend/app/db.py`
- `backend/app/security.py`
- `backend/app/catalog.py`
- `backend/app/agent_tools.py`
- `backend/app/agent_runtime.py`
- `backend/app/intelligence_hub.py`
- `backend/app/knowledge_library.py`
- `docs/API.md`
- `docs/ARCHITECTURE.md`

This document is a code-level repository audit, not a runtime penetration test or production readiness certification.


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
