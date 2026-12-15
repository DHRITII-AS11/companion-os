# AI Security Audit — Repository Code Review

**Baseline:** `main` at `7a8388c55b1aca9ac8fe0d148b51cdcb15812ab5`  
**Assessment type:** Static repository inspection. This is not a penetration test or independent security assessment.

## Controls observed

| Control | Evidence | Assessment |
|---|---|---|
| Principal authentication | `security.py` principal token verification and `require_local_access` | Implemented |
| Tenant-scoped ORM reads | `db.py` loader criteria for Resource, Conversation, Memory, Workflow, Message and WorkflowStep | Implemented in ORM session path |
| Ownership on insert | `db.py` before-flush ownership assignment and child-parent checks | Implemented for listed models |
| Agent tool permissions | `agent_runtime.py` specialist-specific allowlist and revalidation | Implemented |
| Explicit write confirmation | Agent plan execute route requires `confirm=true` | Implemented |
| Concurrent plan protection | Conditional state updates and checkpoints | Implemented |
| Model endpoint transport | `llm.py` requires HTTPS except loopback; redirects disabled | Implemented |
| Model output validation | Callers validate structured response fields and bounds | Implemented at key call sites |
| Untrusted context instruction | `model_chat_reply` explicitly labels user, memory, workspace, document and tool content as untrusted | Prompt-level defence present |

## AI-specific gaps requiring remediation

### P0 — Prompt injection and tool authority boundary
Prompt text alone is not a security boundary. Add adversarial tests proving that malicious instructions in user input, retrieved memory, document chunks and tool outputs cannot expand permissions, disclose secrets or trigger unauthorised writes. Tool authorization must remain a server-side allowlist check.

### P0 — Context and result minimisation
Define a central context builder that includes only principal-authorised records, bounded fields and necessary excerpts. Add regression tests for cross-tenant memory, conversation, document and tool-result leakage.

### P1 — Provider request controls
Add explicit provider allowlisting or deployment policy for `AI_BASE_URL`, response-size and token budgets, request correlation, redacted telemetry, rate/budget controls and clear handling of provider outages. Do not log prompts, credentials or sensitive context by default.

### P1 — Structured tool argument validation
Keep typed schemas and server-side permission checks. Add adversarial argument tests (unknown tools, unexpected keys, oversized payloads, identifier substitution, replay and cross-owner IDs) for each write-capable tool.

### P1 — RAG provenance and citation correctness
Preserve document/chunk provenance through retrieval and response generation. Test that citations reference only retrieved, principal-visible sources and do not imply external verification.

### P1 — Data lifecycle
Define user controls for memory inspection, correction, deletion, retention and consent. Verify deletion across indexes, caches, derived summaries and backups according to the approved retention policy.

## Tests located during inspection

- `backend/tests/test_stage2_authentication.py` contains principal isolation, token revocation and route authentication-boundary tests.
- `backend/tests/test_memory_management.py` contains memory deduplication, lifecycle and hybrid retrieval tests.
- `backend/tests/test_companion_intelligence.py` covers intent classification and curated knowledge retrieval.
- `backend/tests/test_services.py` contains model adapter tests, including rejection of insecure remote base URLs.
- `.github/workflows/daily-os-ci.yml` defines backend tests, migration tests, live sandbox/OCR checks, frontend browser acceptance and build.

The presence of these tests does not prove that the full suite passed for this audit branch. The inspected latest main commit has an associated push workflow run reported as completed/success; no new test run was triggered by this documentation-only audit.

## Explicitly unverified

- Production environment variables and provider allowlist.
- Actual provider key validity and endpoint reachability.
- Live provider responses, latency, quotas and cost.
- Runtime SQL bypasses outside the inspected ORM session path.
- Full adversarial prompt-injection coverage.
- Independent penetration test and external security review.
- Production data retention and deletion guarantees.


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
