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
