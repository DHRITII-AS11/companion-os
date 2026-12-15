# AI Technology Maturity Matrix

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`

Maturity labels describe inspected repository code only, not deployed production status.

| Capability | Repository maturity | Evidence / qualification |
|---|---|---|
| Single configured model adapter | Implemented | OpenAI-compatible structured chat and vision adapter |
| Multi-provider model routing | Not established | No provider registry or selection policy in inspected adapter |
| Structured model output | Implemented with validation | JSON-object output; caller schemas/field checks |
| Streaming model response | Not established | Kernel route is synchronous |
| Deterministic fallback | Implemented | Explicit deterministic local response mode |
| Persistent conversations | Implemented | SQLAlchemy Conversation and Message records |
| Persistent tenant-scoped memories | Implemented | Owner-scoped Memory model and routes |
| Lexical memory retrieval | Implemented | BM25-style ranking |
| Semantic memory retrieval | Optional | Local Sentence Transformers dependency/model path |
| Document ingestion | Implemented | Bounded PDF, DOCX, TXT, Markdown and CSV extraction |
| Lexical document retrieval | Implemented | BM25-style chunk ranking |
| Hybrid RAG | Optional | Local semantic embeddings blended with lexical ranking |
| Durable vector index | Not established | Embedding cache is process-local |
| RAG benchmark | Not established | No measured evaluation report found |
| Specialist catalogue | Implemented | Eight declared agents |
| Specialist tool allowlists | Implemented | Separate legacy and newer registries |
| Human approval for agent plans | Implemented | Explicit confirmation required by registered-tool runtime |
| Checkpointed agent execution | Implemented, bounded | Persisted sequential steps and recovery |
| General distributed agent workers | Not established | No general durable queue/worker contract evidenced |
| Prompt-injection regression suite | Not established | Prompt-level instruction exists; dedicated adversarial suite not located |
| AI observability and cost budgets | Not established | No shared model telemetry/budget contract evidenced |
| Cross-client intelligence contract | Not established | Shared canonical gateway contract awaits architecture decision |

## Phase 0 conclusion

The code-level inventory and gap analysis are documented. This matrix does not certify runtime behaviour, production readiness or independent security. Phase 0 acceptance still requires integration architecture approval from Chat 00 and any additional gates defined in the master roadmap.
