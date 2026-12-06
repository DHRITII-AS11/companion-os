# Workstream 2 — Personal AI & Learning Intelligence

**Branch:** `feature/workstream-2-ai-learning-intelligence`  
**Pull request:** #2 (stacked on Workstream 1)  
**Acceptance status:** Implementation complete; automated verification in progress.

## Concept 1 — Personal AI Kernel

- [x] Deterministic local companion response path remains available without an external model provider.
- [x] Configured-model path uses bounded recent conversation history.
- [x] Conversation and message records are principal-scoped.
- [x] Retrieved memories and workspace records are passed as untrusted context.
- [x] Knowledge Library retrieval is now integrated into both deterministic and configured-model paths.
- [x] Kernel returns source document, page and chunk provenance as `knowledge_sources`.
- [x] Source provenance is persisted in assistant message metadata.
- [ ] Verify new regression tests and full CI.

## Concept 2 — Memory Lifecycle

- [x] Create, list, ranked search, update and delete endpoints.
- [x] Duplicate memory detection and merge of importance/tags.
- [x] Principal-scoped memory ownership and retrieval.
- [x] Local-only optional semantic embeddings; lexical BM25 fallback remains available.
- [x] Memory Manager supports create, edit, cancel, search, refresh and delete.
- [x] Semantic results with non-positive cosine similarity no longer become false-positive matches.
- [ ] Verify new regression tests and full frontend build.

## Concept 3 — RAG & Knowledge Intelligence

- [x] PDF, DOCX, TXT, Markdown and CSV ingestion with bounded upload/extraction.
- [x] Page-aware chunking, searchable provenance and optional OCR for scanned PDFs.
- [x] Hybrid BM25/local-embedding retrieval with lexical fallback.
- [x] Grounded question answering with citations restricted to retrieved chunks.
- [x] Document-derived skill paths and source-derived quizzes.
- [x] Quiz answer keys are not returned to clients; attempt scores are explicitly advisory.
- [x] Semantic retrieval now treats negative cosine similarity as no positive evidence and filters zero-score excerpts.
- [x] Kernel can retrieve relevant Knowledge Library passages with document/page/chunk provenance.
- [ ] Verify new regression tests and full CI.

## Concept 4 — Learner State & Skill Estimation

- [x] Skill state and stage progress are derived from the seven-stage learning journey.
- [x] Lesson completion is not counted as proof of mastery.
- [x] Competency estimation uses accepted challenge assessments and reviewed practical project evidence.
- [x] Confidence is explicit; missing evidence remains insufficient rather than guessed.
- [x] Weakness signals and non-punitive retention refreshers are generated.
- [x] Malformed, non-finite or out-of-range project scores cannot establish mastery.
- [x] Malformed assessment scores are handled without crashing profile generation.
- [ ] Verify learner intelligence regression tests.

## Concept 5 — Adaptive Learning & Recommendations

- [x] Recommendations include numeric priority scores and human-readable explanations.
- [x] Failed recent attempts are prioritized ahead of generic next steps.
- [x] Low verified competency and retention refreshers receive explicit priority.
- [x] Next incomplete stage is identified for each skill.
- [x] Academy overview surfaces priority and reason, not only a generic action.
- [x] Retention refresh requests are idempotent and do not remove XP or progress.
- [ ] Verify recommendation ordering tests and frontend build.

## Concept 6 — Learning Academy Workflow

- [x] Capability paths and prerequisite-aware skill progression.
- [x] Seven-stage evidence-based progression: understand, visualize, explore, investigate, solve, practice and demonstrate.
- [x] Course/lesson CRUD, ordering, content versioning and progress provenance.
- [x] Editing lesson content invalidates stale completion evidence instead of silently preserving it.
- [x] Knowledge Library documents can create skill paths and source-grounded quizzes.
- [x] Engineering Arena challenge assessments and reviewed project evidence feed learner intelligence.
- [x] Activity events connect quiz submissions to the learner activity stream.
- [ ] Verify all existing Academy and new Workstream 2 regression tests.

## Regression tests added in this workstream

- Kernel chat retrieves Knowledge Library excerpts and returns document/page/chunk provenance.
- Memory retrieval excludes unrelated negative-cosine results.
- RAG retrieval excludes unrelated negative-cosine chunks.
- Adaptive recommendations rank recent failed evidence first and explain the reason.
- Malformed assessment/project scores cannot establish mastery.

## Verification gate

Workstream 2 is only marked **VERIFIED** after the pull-request CI completes successfully, including:
- backend test suite and compile checks;
- SQLite and PostgreSQL migration integration;
- live Docker sandbox and scanned-PDF OCR checks;
- frontend UX/browser/accessibility tests;
- frontend production build.

No Workstream 3 implementation is included in this branch.
