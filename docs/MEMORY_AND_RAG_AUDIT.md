# Memory and RAG Audit

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

## Memory

### Existing implementation

- `Memory` records persist category, content, importance, tags, creation time and owner.
- Database session criteria restrict memory reads to the active principal.
- API routes for list/create/update/delete/search require an authenticated principal.
- Creation performs category-scoped duplicate detection and merges importance/tags.
- Retrieval ranks memories using BM25-style lexical scoring.
- When a local embedding model is configured and available, retrieval blends semantic and lexical scores.
- If semantic model loading or inference fails, retrieval falls back to lexical results.

### Limits

- No vector database or durable embedding index was found in the inspected implementation.
- Semantic embeddings are cached in process memory and are not persisted as a versioned index.
- Memory extraction from conversations, consent/confirmation policy, expiry/retention semantics, provenance, correction workflows and cross-record deletion propagation were not established by this audit.
- Ranking has no measured offline evaluation report in the inspected artifacts.

## Knowledge library / RAG

File: `backend/app/knowledge_library.py`

Observed features:
- Upload support for PDF, DOCX, TXT, Markdown and CSV.
- Bounded upload size, extraction size, PDF page count, OCR page count, OCR pixel budget and per-page OCR timeout.
- Chunking uses approximately 1,100-character chunks with 140-character overlap.
- Lexical BM25-style ranking is always available.
- Optional semantic retrieval uses Sentence Transformers only from a locally available model path (`local_files_only=True`).
- Hybrid ranking combines semantic and lexical scores when embeddings are available.
- Library Q&A can return extractive passages and, when a model is configured, a model-assisted answer with source references.

## Ownership and access observations

- Uploaded knowledge documents are stored as `Resource(resource_type="knowledge_document")`.
- The request-scoped database hook assigns the active principal as owner for new resources.
- Owner-scoped ORM filtering applies to Resource queries. The `knowledge_document` shared type exception allows explicitly ownerless seeded catalogue documents to be read across principals; ordinary user uploads receive an owner.
- Selected document IDs are checked against the principal-visible set before library Q&A.
- This is a code-level assessment; no independent SQL bypass or deployed database test was executed for this audit.

## RAG risks and missing evidence

1. No labelled retrieval evaluation dataset or Recall@K / Precision@K / MRR report was found.
2. No reranker or query-rewrite stage was established.
3. The embedding cache is process-local, non-durable and not a versioned vector index.
4. No formal re-embedding/re-index migration process was found.
5. Retrieved text is included as untrusted context in the chat prompt, but dedicated adversarial tests for malicious instructions embedded in documents were not identified in the inspected test set.
6. Citation correctness and groundedness are not measured by a repeatable automated evaluator.
7. Model answer quality and retrieval latency SLOs are not documented.

## Phase 1 recommendations

- Preserve the existing knowledge library and retrieval APIs.
- Define a shared retrieval result schema with document/chunk IDs, owner scope, source provenance, score, retrieval mode and timestamps.
- Add an offline, versioned retrieval evaluation corpus.
- Establish explicit document-level access checks before context assembly.
- Add adversarial prompt-injection tests and make it impossible for retrieved text to alter system policy or tool permissions.
- Keep lexical fallback functional if semantic retrieval is unavailable.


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
