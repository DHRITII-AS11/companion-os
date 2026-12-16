# WS-03 Phase 10 — AI Security and Governance

**Status:** WS-03-owned guardrail primitives and regression tests implemented; platform-wide security acceptance remains open.

## Controls
- Existing principal authorization remains mandatory for all Landing routes.
- Retrieval applies owner filtering before document payload ranking/loading.
- Guest actor policy remains fail-closed pending Chat 06 signed guest resolver.
- Model output and retrieved/tool content remain untrusted data.
- Untrusted context is explicitly classified, deduplicated and bounded.
- Actor/resource scope helper rejects cross-principal resource access.
- Public SSE uses the allowlisted projection in the orchestration store.
- No provider secrets, private prompts, chain-of-thought or raw tool outputs are placed in public events.

## Required external acceptance
Chat 00 composition and global policy, Chat 06 guest identity, Chat 07 cross-tenant/prompt-injection/tool-bypass/secret-leakage testing, and canonical executor sandbox controls remain dependencies. This document does not claim a penetration test or production security certification.
