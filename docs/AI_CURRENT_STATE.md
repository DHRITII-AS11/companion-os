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
