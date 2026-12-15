# WS-03 Phase 13 — Testing and Acceptance

**Status:** WS-03 regression suite expanded. Full acceptance requires checks on the exact proposed merge commit.

## Test layers
- Unit: adapter schemas/budgets, access policy, usage validation, modality policy, context guardrails, evidence verification and evaluation metrics.
- Integration: provider adapter, actor-authorized retrieval, task persistence, event replay, tool/MCP permission gates and startup recovery.
- End-to-end: visitor-to-companion request, task event projection, verified outcome and truthful response. Requires Chat 00 composition and Chat 02/04/05/06/07 integration.
- Security: tenant isolation, prompt injection, guest escalation, tool permission bypass, RAG ACL and secret leakage.

## Current evidence
- Existing WS-03 tests plus backend/tests/test_landing_intelligence_quality.py.
- GitHub Actions exact-head CI must be checked after each code commit; earlier-head success is not accepted for a newer SHA.
- Independent Chat 07 validation and Chat 00 final approval are deferred, not waived.
