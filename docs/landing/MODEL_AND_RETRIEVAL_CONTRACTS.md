# Model Routing and Retrieval Context Contracts

**Contract version:** 1.0.0  
**Phase:** 2 — Shared Technical Contracts

## 1. Boundary and authority

The model router and context builder are internal application interfaces. They are not browser APIs. The current `backend/app/llm.py` is an optional OpenAI-compatible JSON adapter configured by `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL`; no provider is called unless configured. v1 must reuse this boundary rather than create a second provider client.

Model output is untrusted proposal data. It cannot authenticate an actor, authorize a capability, choose an owner, override a guest policy, approve a side effect or declare a task verified/completed.

## 2. Model request interface

```json
{
  "request_id": "UUID",
  "task_id": "UUID",
  "purpose": "intent_classification",
  "model_policy": "landing-model-v1",
  "messages": [{"role": "user", "content": "..." }],
  "authorized_context": [{
    "context_id": "UUID",
    "kind": "retrieval_chunk",
    "content": "bounded authorized text",
    "source_ref": "opaque-id"
  }],
  "response_schema": {"type": "object"},
  "limits": {
    "max_output_tokens": 1200,
    "deadline_ms": 45000,
    "max_context_chars": 40000
  }
}
```

Purpose enum: `intent_classification`, `plan_proposal`, `response_synthesis`, `capability_argument_draft`. Each purpose has its own response schema and token/deadline budget. No general-purpose "execute tool" model purpose exists. System/developer prompts are server-owned and are not included in client-visible responses.

## 3. Model response interface

```json
{
  "request_id": "UUID",
  "provider": "configured-provider",
  "model": "configured-model",
  "schema_version": "1.0.0",
  "content": {},
  "usage": {"input_tokens": 100, "output_tokens": 120},
  "latency_ms": 840,
  "finish_reason": "stop"
}
```

The adapter validates provider response shape, output size and purpose-specific JSON Schema before returning. Invalid output is rejected and may be retried once under a bounded policy; no malformed or partial object reaches execution. Provider names, model names and token usage may be logged in operational telemetry subject to privacy policy; API keys and raw provider headers never leave the adapter.

## 4. Intent and plan proposal schemas

A plan proposal contains:
- `summary`: concise user-facing objective;
- `steps[]`: ordered list, maximum 20;
- `capability_id`: must match a trusted server registry entry;
- `capability_version`: must match an enabled compatible version;
- `arguments`: validated against that capability's input schema;
- `expected_effect`: safe user-facing effect summary;
- `depends_on[]`: prior step IDs only; no cycles.

The proposal cannot contain executable code, URLs as arbitrary tool targets, permission grants, identity claims, confirmation outcomes or database state transitions. The orchestrator validates dependencies and policy independently. Model refusal/unavailability maps to a controlled degraded response, not a fabricated plan.

## 5. Retrieval request interface

```json
{
  "query": "authorized context query",
  "actor": {"kind": "principal", "id": "opaque-server-resolved-id"},
  "task_id": "UUID",
  "sources": ["knowledge_library", "conversation"],
  "filters": {"freshness": "prefer_recent"},
  "limits": {"max_chunks": 8, "max_chars": 12000}
}
```

Actor is injected by the server, never copied from client/model input. Source enum v1: `conversation`, `knowledge_library`, `public_catalog`. Private memory is not a default landing retrieval source and requires a separately approved consent/retention contract. Guest may access only explicitly public sources.

Authorization and ownership filtering happen before text is loaded into model context. A retrieval implementation must not fetch broadly and rely on the model to ignore unauthorized chunks. Retrieval returns only authorized, bounded records with provenance.

## 6. Retrieval result interface

```json
{
  "query_id": "UUID",
  "retrieval_version": "landing-retrieval-v1",
  "results": [{
    "context_id": "UUID",
    "source_kind": "knowledge_library",
    "source_ref": "opaque-authorized-reference",
    "title": "Document title",
    "excerpt": "bounded excerpt",
    "locator": {"page": 3, "chunk": 4},
    "score": 0.82,
    "created_at": "RFC3339",
    "updated_at": "RFC3339",
    "access_checked": true
  }],
  "truncated": false
}
```

The service records provenance and access decision. `access_checked` must be true for every returned result; false is a hard failure. Never return secret metadata, private document existence, raw file paths or unrestricted content. Scores are ranking signals, not truth/confidence guarantees.

## 7. Grounding and response synthesis

Assistant responses may include:
- `text`: user-facing answer;
- `evidence[]`: source references the actor can open;
- `actions_performed[]`: verified capability outcomes only;
- `limitations[]`: missing provider, retrieval, permission or partial execution disclosures;
- `task_status`: authoritative task status.

Citations must refer to returned authorized evidence. If evidence is absent, do not fabricate citations. The model cannot report an action as performed unless the capability adapter returned a verified result. Partial completion and unknown side-effect outcomes must be stated explicitly.

## 8. Failure and fallback contract

| Condition | Contract behavior |
|---|---|
| Provider unconfigured | Deterministic/retrieval fallback only when task semantics permit; otherwise explicit degraded error |
| Provider timeout/5xx | Bounded retry only for safe inference; then degraded result |
| Invalid JSON/schema | Reject, one bounded retry, then fail safely |
| Retrieval unavailable | Continue only if task permits; disclose missing grounding |
| No authorized results | Return empty result; do not disclose existence of unauthorized sources |
| Prompt injection in retrieved/tool content | Treat as data; do not elevate instructions |
| Budget exceeded | Stop model request; no capability execution from partial output |
| Provider response claims success | Ignore as authority; verify via capability/domain state |

## 9. Existing implementation mapping and explicit gaps

- `llm.py`: optional JSON/vision adapter; no general landing-purpose schema routing yet.
- `knowledge_library.py`: document ingestion/chunking and retrieval; lexical BM25 fallback and optional local embeddings. It is not a managed vector database.
- `companion_intelligence.py` and services: curated knowledge/intent/context mechanisms exist, but are not the complete landing orchestration contract.
- Private memory use, cross-source ranking, freshness guarantees and model evaluations require explicit opt-in/validation before activation.
