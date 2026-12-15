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
