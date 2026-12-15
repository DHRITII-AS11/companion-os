# Phase 7 — Live Security and AI Governance Audit

**Checkpoint:** 2026-12-15  
**Disposition:** IN PROGRESS / NOT ACCEPTED  
**Branch:** `docs/landing-phase7-security-ai-governance`  
**Contract baseline:** Landing v1.0.0 frozen.  
**Scope rule:** This is an evidence-backed initial audit, not a penetration test or security certification. Findings remain open until owner fixes and exact-SHA regression evidence exist.

## 1. Verified repository observations

### SEC-OBS-001 — Principal credential validation

Inspected `backend/app/security.py` on the Chat 00 composition candidate. The principal token verifier checks HMAC-SHA256 signature, fixed algorithm/type, issuer/audience, subject shape, integer temporal claims, expiry/not-before/issued-at bounds and maximum TTL. `require_local_access` resolves an active `UserIdentity`, checks token version for revocation and attaches the principal to request/session context. Production configuration rejects short/equal master and principal secrets, wildcard/non-HTTPS CORS, SQLite, non-PostgreSQL/TLS database URLs, unsafe host settings and out-of-range request/upload/token/rate-limit/scheduler settings.

**Evidence limitation:** This is source inspection, not proof that every route uses the dependency or that every negative case passes. A route/resource auth matrix and exact tests are still required.

### SEC-OBS-002 — ORM tenant-scoping controls

Inspected `backend/app/db.py`. Request-scoped `PrincipalScopedSession` forces SELECT refresh for selected scoped entities on identity-map `get`; `do_orm_execute` adds owner criteria for Resource, Conversation, Memory, Workflow, Message, WorkflowStep and other owner-scoped entities; `before_flush` assigns missing owners and validates Message/WorkflowStep parent ownership. Shared catalogue resource types are explicitly enumerated and read-only for ordinary principal sessions.

**Evidence limitation:** These SQLAlchemy hooks do not prove raw SQL/Core, bulk DML, background jobs, exports, SSE, retrieval or every direct engine/session call is tenant-safe. The required complete callsite inventory and cross-tenant negative tests are absent. Treat coverage as partial.

### SEC-FIND-001 — Process-local limiter is not a distributed abuse control

The inspected `backend/app/security.py` defines `SlidingWindowRateLimiter` with an in-process deque and lock; its own docstring states that production multi-worker deployments need a shared store. This primitive cannot enforce a global quota across multiple worker processes. A separate shared rate-limit function is imported by the composition root, but this audit has not yet established every relevant endpoint's call path and whether the shared implementation is used consistently.

- Severity: **High if used as the production enforcement path; otherwise Medium defense-in-depth gap**.
- Owner: WS-06 / platform owner; Chat 00 coordinates.
- Required action: inventory all limiter callsites; prove all production-facing guest/auth/task admission paths use an atomic shared store; add multi-process/concurrent quota tests; remove or clearly constrain process-local limiter from production enforcement.
- Status: **OPEN / impact scope unverified**. Do not claim an exploitable production bypass without confirming callsites.

### SEC-FIND-002 — Composition candidate CI failure blocks integrated security validation

PR #69 exact head `c61e87b832c79e5fd54131fb871b58bba4a3557e`, workflow run `49494324988`: backend test job failed at “Run backend tests and SQLite migration suite”; frontend browser acceptance/build passed. The known failing assertion is in WS-03-owned tests and expects the Landing route to remain absent after Chat 00 router registration.

- Severity: **High integration blocker**, not evidence of a production vulnerability.
- Owner: WS-03 for its test correction; Chat 00 for rebuilding the composition candidate.
- Status: **OPEN**.

### SEC-FIND-003 — No independent security verification on an integrated candidate

WS-07 PR #57 exact head `43e2e7a6fed8db13029980acd193bdec280a6638` has no exact-head `pull_request` workflow run returned. No pinned integrated candidate manifest or independent cross-workstream conformance/security/E2E result is available in the current evidence set.

- Severity: **High assurance gap / phase exit blocker**.
- Owner: WS-07; Chat 00 coordinates candidate manifest.
- Status: **OPEN**.

## 2. Carry-forward integration security constraints

- WS-01 PR #37 exact-head run `49485172881` failed on a test expectation that attempts to promote client-supplied cue provenance. Preserve safe provenance downgrade; fix the test, not the trust boundary.
- WS-06 PR #55 exact-head run `49494059299` succeeded, but WS-03 consumption of the trusted actor resolver and guest A0 negative evidence remain unverified.
- WS-04 PR #47 exact-head run `49492868350` succeeded, but transcript confirmation/UI handshake and physical-device verification remain open.
- WS-05 current PR #54 head is `f75d77e4e389da99c0c10b6cb9f56f003462d035`; prior success `49491109808` belongs to older head `8e8bd6268fbf708d65e29e64bbfd480f44ce12ce`, so current exact-head CI must be fetched before claiming green.
- Capability execution remains disabled/fail-closed. Do not enable it based on card visibility, model output, isolated CI or documentation.

## 3. Security audit coverage still required

- [ ] Enumerate all FastAPI routes and map auth dependency, actor type, resource owner, access tier and deny behavior.
- [ ] Inventory SQLAlchemy Core/raw SQL/direct engine use and verify tenant predicates.
- [ ] Inventory background workers, startup recovery, scheduler, SSE/replay/cancel/export and retrieval paths with explicit actor context.
- [ ] Inspect guest token issuance, resolution, expiry/revocation, quota atomicity and A0 allow/deny tests on WS-06 current head.
- [ ] Inspect WS-03 prompt construction, retrieval authorization-before-context, untrusted input handling and structured output validation.
- [ ] Verify capability registry/policy/executor seam remains deny-by-default and no parallel executor exists.
- [ ] Inspect voice transcript confirmation and provenance validation tests.
- [ ] Inspect CI workflow permissions, dependency pinning, artifact provenance and deployment-secret exposure.
- [ ] Run secret-canary tests across responses/logs/traces/frontend bundles/artifacts.
- [ ] Run concurrency/multi-process quota tests and bounded request/context/retry tests.
- [ ] Obtain WS-07 independent security/conformance/E2E evidence against a pinned candidate.
- [ ] Fix/retest all Critical/High findings and document residual risk owners.

## 4. Owner coordination performed

- WS-01 PR #37 comment `7728402607`.
- WS-03 PR #44 comment `7728403393`.
- WS-07 PR #57 comment `7728404163`.

These comments request implementation/evidence only. No owner approval, review sign-off or merge authorization was requested.

## 5. Phase 7 disposition

**Phase 7 remains IN PROGRESS and is not accepted.** The source inspection confirms several existing security controls, but route coverage, raw SQL/Core coverage, guest boundary evidence, retrieval/model safeguards, capability controls, secret redaction, abuse-resistance tests and independent integrated verification are not yet demonstrated. The current record contains open assurance gaps and one potentially high distributed-rate-limit concern whose production callsite impact remains unverified. Phase 6 remains BLOCKED; its blockers carry into Phase 7.
