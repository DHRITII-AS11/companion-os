# Landing Security Findings Register

**Last evidence baseline:** 2026-12-15 records supplied by Chat 00.  
**Status semantics:** OPEN, IN PROGRESS, MITIGATED-UNVERIFIED, VERIFIED, ACCEPTED RISK. Only VERIFIED requires exact-head test evidence. ACCEPTED RISK requires final authorized approval.

| ID | Severity | Finding / evidence gap | Owner | Implementation action | Status |
|---|---|---|---|---|---|
| SEC-FIND-001 | Low | Shared database rate-limit concurrency and guest quota evidence not demonstrated on current exact head. | Chat 00 + WS-06 | Run PostgreSQL multi-connection race tests; verify guest admission path and persisted quota count. | IN PROGRESS |
| SEC-FIND-002 | High | Composition candidate and WS-03 backend failures prevent integrated security validation. | Chat 00 + WS-03 | Correct producer tests/behavior, rebuild composition candidate and run exact-head suites. | OPEN |
| SEC-FIND-003 | High | No independent WS-07 security/conformance/E2E evidence on a pinned integrated candidate. | WS-07 + Chat 00 | Pin exact candidate SHA and publish run-linked evidence manifest. | OPEN |
| SEC-FIND-004 | High | Route/resource authorization inventory is partial; mounted router internals are not exhaustively mapped. | Chat 00 + domain owners | Complete route-by-route actor/dependency/owner/deny matrix. | OPEN |
| SEC-FIND-005 | High | Raw SQL/Core/direct-engine/background-worker tenant coverage is not fully inventoried or tested. | Chat 00 + domain owners | Inventory all callsites and add cross-tenant negative tests with explicit trusted actor context. | OPEN |
| SEC-FIND-006 | Medium | Guest A0 allow/deny matrix and trusted actor resolver consumption are not proven by principal-token tests. | WS-06 + WS-03 | Add guest-only credential, private-resource denial, mutation/capability denial and resolver integration tests. | OPEN |
| SEC-FIND-007 | High | Prompt-injection and retrieval authorization-before-context evidence is incomplete on current WS-03 head. | WS-03 | Add poisoned-document, malicious transcript and model-proposed capability denial tests. | OPEN |
| SEC-FIND-008 | Medium | Voice transcript confirmation and untrusted provenance handling require current producer/device evidence. | WS-01 + WS-04 | Preserve provenance downgrade; verify transcript confirmation and device interruption tests. | OPEN |
| SEC-FIND-009 | Medium | Capability-card projection must remain metadata-only and policy-derived; executor stays disabled. | WS-05 + Chat 00 | Verify no card/model payload can invoke or grant capability; test deny-by-default. | IN PROGRESS |
| SEC-FIND-010 | Medium | Frontend source and generated bundle scanning is implemented and passed in governance CI; runtime logs, traces and CI artifacts remain unscanned. | Chat 00 + platform | Run scanner against generated artifacts and configured synthetic canaries in controlled CI. | IN PROGRESS |

## Handling rules
- Findings are not closed by documentation updates, isolated producer CI, or a green run on a stale SHA.
- Critical/High issues block the affected feature and integrated candidate.
- Never weaken provenance, tenant, guest or capability boundaries to satisfy a test.
- Keep capability execution disabled until canonical registry/policy/executor and approval/idempotency/audit controls are demonstrated.
- Final residual-risk acceptance occurs only during the collective approval pass.
