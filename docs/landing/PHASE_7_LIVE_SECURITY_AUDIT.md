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

### SEC-FIND-001 — Distributed limiter assurance evidence incomplete (downgraded)

The inspected `backend/app/main.py` request middleware selects `consume_shared_rate_limit(...)` when `settings.environment == "production"`; database errors fail closed with HTTP 503. The process-local `SlidingWindowRateLimiter` is selected only outside production (development/test). The shared implementation in `backend/app/security.py` uses a database-backed fixed-window counter with atomic SQL increment and handles the first-insert race through rollback plus retry.

- Severity: **Low / assurance gap**, not a confirmed production distributed-rate-limit bypass.
- Owner: Chat 00/platform; WS-06 owns guest-specific quota paths.
- Remaining action: add/confirm concurrent multi-connection PostgreSQL tests for first-bucket creation and counter increments; verify guest-specific quota enforcement on the WS-06 path and record exact CI evidence.
- Status: **PARTIALLY MITIGATED BY EXISTING IMPLEMENTATION; concurrency evidence still open**. The current code does not support claiming that production requests use the process-local limiter.



### SEC-OBS-003 — Landing router principal boundary and task lifecycle

Inspected the WS-03 router at `backend/app/landing/orchestration/router.py` on the integrated candidate branch. The session, conversation, task creation, task reads, cancellation and event streaming handlers shown in the router use `Depends(require_local_access)`; `_principal` rejects implicit legacy-local identity and requires a resolved user ID. Conversation/task lookups include owner predicates, task mutations use owner-bound conditional updates, and event streaming preauthorizes ownership before returning the stream. Task creation uses the database-backed shared rate limiter. Retrieval implementation filters `Resource.owner_id == actor_id` before loading/ranking document chunks and emits opaque source references.

**Evidence limitation:** This is a source-level sample of the Landing router, not an exhaustive route inventory or dynamic negative-test result. The WS-03 suite contains explicit principal guard, cross-principal task read/event denial, retrieval owner-filter and model-citation allow-list tests, but the latest exact-head backend CI run for PR #44 failed. These tests are not counted as passing evidence until the suite passes.

### SEC-OBS-004 — Production request limiter selects shared database counter

Inspected the composition middleware in `backend/app/main.py` and `consume_shared_rate_limit` in `backend/app/security.py`. Production selects the database-backed shared counter; development/test selects the in-process limiter. On shared-counter exceptions, the middleware fails closed with 503. The current gap is concurrency regression evidence and verification of every guest-specific limiter call path, not proof of process-local production enforcement.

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

- [ ] Complete exhaustive FastAPI route inventory and map auth dependency, actor type, resource owner, access tier and deny behavior; Landing router source inspection is only a partial map.
- [ ] Inventory SQLAlchemy Core/raw SQL/direct engine use and verify tenant predicates.
- [ ] Inventory background workers, startup recovery, scheduler, SSE/replay/cancel/export and retrieval paths with explicit actor context.
- [ ] Inspect guest token issuance, resolution, expiry/revocation, quota atomicity and A0 allow/deny tests on WS-06 current head.
- [ ] Inspect WS-03 prompt construction, retrieval authorization-before-context, untrusted input handling and structured output validation.
- [ ] Verify capability registry/policy/executor seam remains deny-by-default and no parallel executor exists.
- [ ] Inspect voice transcript confirmation and provenance validation tests.
- [ ] Inspect CI workflow permissions, dependency pinning, artifact provenance and deployment-secret exposure.
- [ ] Run secret-canary tests across responses/logs/traces/frontend bundles/artifacts.
- [ ] Run concurrent PostgreSQL/multi-connection quota tests (shared fixed-window counter exists; regression evidence remains outstanding) and bounded request/context/retry tests.
- [ ] Obtain WS-07 independent security/conformance/E2E evidence against a pinned candidate.
- [ ] Fix/retest all Critical/High findings and document residual risk owners.

## 4. Owner coordination performed

- WS-01 PR #37 comment `7728402607`.
- WS-03 PR #44 comment `7728403393`.
- WS-07 PR #57 comment `7728404163`.

These comments request implementation/evidence only. No owner approval, review sign-off or merge authorization was requested.

## 5. Phase 7 disposition

**Phase 7 remains IN PROGRESS and is not accepted.** The source inspection confirms several existing security controls, but route coverage, raw SQL/Core coverage, guest boundary evidence, retrieval/model safeguards, capability controls, secret redaction, abuse-resistance tests and independent integrated verification are not yet demonstrated. The current record contains open assurance gaps and one potentially high distributed-rate-limit concern whose production callsite impact remains unverified. Phase 6 remains BLOCKED; its blockers carry into Phase 7.


## 6. Chat 00 implementation addendum — 2026-12-15

The following additional regression coverage has been implemented on the Chat 00 security-test branch (PR #77); it is separate from and does not modify WS-owned implementation files:

- Principal-token tests exercise signed-but-invalid claims, strict header validation, signature tampering, malformed segment counts and a valid boundary token.
- Secret-field tests exercise nested camelCase/provider aliases and confirm ordinary non-credential metadata remains accepted.
- Platform tenant-isolation tests exercise owner-filtered Resource reads, owner-filtered bulk updates, allow-listed shared catalogue reads, denial of unknown ownerless resource types, foreign-parent child creation denial and shared-catalogue immutability.
- A contention test exercises the process-local sliding-window limiter's lock-protected budget under concurrent threads.
- Structured-model adapter tests exercise HTTPS enforcement, disabled redirects, bounded token request settings, object-only JSON output, invalid JSON and oversized model responses.

**Exact test branch head at this addendum:** `e2aa4d3c14810ca5deab5cfee9a598728c5e93c4`. The workflow run for the immediately preceding head was cancelled when a newer commit arrived; a fresh workflow run for this head is being tracked. Do not count these new tests as passing until that exact-head run completes successfully.

### Remaining unverified controls — explicit boundaries

- Guest-specific opaque token issuance/resolution, A0 deny matrix and guest quota are WS-06-owned and are not present in this Phase 7 base branch. They remain unverified here; do not infer guest security from principal-token tests.
- Landing router task/SSE/retrieval route authorization requires the WS-03 implementation branch/candidate and is not available in this Phase 7 governance base. It remains an integration-dependent security evidence gap.
- The current ORM regression coverage does not prove raw SQL/Core, direct engine calls, every background job, export or every scheduler callsite is tenant-safe. A complete inventory and owner-context tests remain required.
- The process-local limiter test is not a distributed PostgreSQL concurrency test. Shared database limiter first-insert and multi-connection race evidence remains outstanding.
- AI adapter boundary tests do not constitute full prompt-injection testing of WS-03 prompts, retrieved documents, citations or model-to-capability policy.
- Voice provenance/transcript confirmation and WS-05 capability-card trust boundaries remain producer-owned evidence gaps.
- No secret-canary scan across runtime logs, traces, frontend bundles and CI artifacts has been executed.
- No independent WS-07 security/conformance run on a pinned integrated candidate has been demonstrated.

**Disposition remains IN PROGRESS / NOT ACCEPTED.** The addendum records implementation coverage only. It does not clear Phase 6, enable capability execution, claim penetration testing, or authorize merge/release.


## 7. Source-level control map — inspected WS-03 producer head

Inspected WS-03 source branch `feat/landing-ws03-intelligence-gateway` (source inspection only; no WS-03 files modified):

| Surface | Observed control | Remaining evidence |
|---|---|---|
| `backend/app/landing/orchestration/router.py` — `GET /session`, conversation/task handlers | Route handlers shown use `Depends(require_local_access)`; `_principal` rejects legacy-local or malformed actor IDs; conversation lookup includes `Resource.owner_id == actor_id`. | Exhaustive route-by-route matrix including all methods, SSE/replay/cancel and malformed/expired token cases. |
| Landing task/conversation resource access | Explicit actor ID is passed into ownership lookups and task-store helpers. | Cross-principal read/write/stream/cancel negative tests against a pinned integrated candidate. |
| `backend/app/landing/orchestration/capabilities.py` | No registry or executor implementation; injected protocols are required; default service has no dependencies; invocation fails closed when any dependency is missing. Model-proposed IDs are resolved against actor-visible canonical descriptors and checked against deterministic policy. | Regression tests for prompt injection, unknown/mismatched capability IDs, policy disagreement, approval replay/idempotency and proof no executor runs on denial. |
| `backend/app/db.py` | Principal-scoped ORM loader criteria cover Resource, Conversation, Memory, Workflow, Message, WorkflowStep, ActivityEvent, ActivityConsent/history, BusinessLedgerEntry, Notification and SecurityAuditEvent. Shared Resource types are allow-listed; ownerless unknown types are filtered. New child rows validate parent ownership; shared catalogue rows are immutable. | Raw SQL/Core/direct engine callsite inventory, all ORM entity coverage, background actor-context proof and multi-principal concurrency tests. |
| `backend/app/db.py` — shared limiter | Fixed-window bucket increment is a SQL atomic update; first-insert uniqueness race rolls back and retries as an atomic increment. | Multi-connection PostgreSQL contention test proving exactly the configured number of requests pass; guest-specific quota path. |
| `backend/app/llm.py` on Phase 7 base | Structured adapter enforces HTTPS except local development, disables redirects, bounds response length and requires JSON object output. | Prompt-injection tests in WS-03 prompt/retrieval/capability flow; schema-specific validation and untrusted citation handling. |

The table is a partial source-level map, not an exhaustive route/SQL inventory or a claim that these controls are independently accepted. The WS-03 branch is a producer branch; integrated behavior is not inferred from this inspection.

### CI evidence update

PR #77 exact head `e2aa4d3c14810ca5deab5cfee9a598728c5e93c4`, workflow run `49499018716`: SUCCESS. Backend tests and SQLite migration suite, PostgreSQL migration integration suite, frontend browser acceptance/accessibility and build all completed successfully. This is Chat 00 regression evidence only.

Owner remediation/evidence requests were posted:
- WS-03 PR #44 comment `7728861380`.
- WS-06 PR #55 comment `7728862382`.
- WS-04 PR #47 comment `7728863170`.
- WS-07 PR #57 comment `7728864009`.

No owner approval was requested. All owner evidence remains pending until exact current heads and runs are independently refreshed.


### Current producer CI refresh (2026-12-15)

| PR | Exact head | Workflow | Result | Security relevance |
|---|---|---|---|---|
| WS-01 #37 | `43389d7712d6e6d07060bd12caad2aef5f003251` | `49485172881` | FAILURE: generated GLB viewer acceptance; 5 browser projects expect `forced_alignment` but receive `estimated_grapheme`. Backend and GLB generation pass. | Keep untrusted provenance downgraded; WS-01 must correct fixture/expectation, not weaken renderer trust rules. |
| WS-03 #44 | `cb21ef33621bc1582b9552c8c943ce0e4e11c0c7` | `49498923264` | FAILURE: backend 4 failed / 413 passed; frontend passes; PostgreSQL migration suite skipped after backend failure. Three failures report invalid/unavailable agent descriptors; one task recovery expectation differs. | Current WS-03 integrated security candidate is not green. Owner remediation request posted as comment `7728906509`. |
| WS-04 #47 | `4b06e8282a889cc51aa3b706748ea1934b28b361` | `49492868350` | Backend/frontend SUCCESS. | Does not replace transcript confirmation, provenance or physical-device acceptance evidence. |
| WS-06 #55 | `6ad079a1335086b55ecc5b54057dc04a616e792b` | `49494059299` | Backend/frontend SUCCESS. | Does not by itself prove guest A0 deny matrix, resolver consumption or concurrent guest quota behavior. |
| WS-07 #57 | `43e2e7a6fed8db13029980acd193bdec280a6638` | No exact-head PR workflow run returned. | NOT VERIFIED. | Independent integrated security evidence remains missing. |

Chat 00 PR #77 exact head `e2aa4d3c14810ca5deab5cfee9a598728c5e93c4`, run `49499018716`: SUCCESS for backend tests, SQLite migration suite, PostgreSQL migration integration suite, frontend browser acceptance/accessibility and build. This is not producer or integrated-candidate acceptance.

The latest Phase 7 governance PR #71 head is `6d937dee87103e5239d9e96f0f82a46dc76a80df`; exact-head run `49499827885` is pending at the time of this update.


## 8. Source inventory and exact-head CI correction — 2026-12-15

Chat 00 added `docs/landing/PHASE_7_ROUTE_AND_PERSISTENCE_INVENTORY.md` at commit `c85f3d1278d0cda4281fbb74fd8d2a197f5ba429`. It records 54 route decorators directly declared in the inspected composition root, nine Landing router decorators, and concrete persistence/worker callsites from the inspected files. It explicitly labels the inventory partial: included routers and repository-wide raw SQL/Core/direct-engine usage are not exhaustively enumerated, and route decorators are not treated as proof of authorization.

The inventory also records the public `GET /capabilities` Landing handler as returning an empty list without a principal dependency. Capability invocation remains unavailable; do not infer authorization from the empty projection.

### Workflow status correction

The previously pending Phase 7 governance workflow run `49499827885` for head `6d937dee87103e5239d9e96f0f82a46dc76a80df` is now **completed / cancelled**, not passed. The exact-head PR workflow result therefore remains unverified for the latest governance head. PR #77's exact-head run `49499029268` is confirmed **SUCCESS** for its test-only branch head `e2aa4d3c14810ca5deab5cfee9a598728c5e93c4`.

### Current disposition

The new inventory is a Chat 00-owned implementation deliverable, not a complete authorization matrix. The outstanding work depends on producer-owned implementation/evidence (WS-03, WS-04, WS-05, WS-06 and WS-07), plus distributed PostgreSQL quota tests and secret-canary scanning. Phase 6 remains BLOCKED. Phase 7 remains IN PROGRESS / NOT ACCEPTED; no merge, security certification or release is authorized.


## 9. Latest implementation and CI refresh — 2026-12-15

### Governance branch exact-head result

- PR #71 head `b105215833e306d633b7257c9d91064456cb1345`.
- Exact-head `pull_request` workflow run `49500791380`: **SUCCESS** (backend and frontend jobs).
- The earlier run `49499827885` for a prior head remains cancelled; it is superseded by the successful run above.
- Cloudflare's separate preview bot reported a failed/not-deployed preview for the docs-only PR head. This is not a GitHub Actions failure and no deployment is claimed or required for this documentation-only security branch.

### Chat 00 CI integration change for WS-07

Updated `.github/workflows/daily-os-ci.yml` on Chat 00 composition PR #75 to:
- include `tests/landing/**` in push and pull-request path filters;
- add a separate `landing-integration` job that installs the locked backend dependencies and runs `tests/landing/run_phase4_composition.sh`;
- conditionally run that job only when the focused runner exists in the candidate checkout, so the composition-only PR does not report a false green for tests that are not present.

Workflow commit: `ac14d149f5cea2dd7a652064968c3f8e610de87d`. This is Chat 00-owned shared CI integration. PR #78 remains based on the previous #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`; its branch must synchronize with the updated base before an exact-head run can include the new job. No WS-07-owned files were modified.

### Fresh WS-03 producer evidence

WS-03 PR #44 advanced to head `c1ba46aaeb70ca16ea0a5439385f65accb54ac33`. Exact-head workflow `49501619410`: **FAILURE**; frontend job succeeded, backend test step failed with **16 failed, 419 passed, 4 skipped**. The log confirms the WS-03 task-recovery expectation still differs (`skipped: 0` vs expected `1`); it also includes repeated Landing presentation test failures because `derive_companion_state` is invoked with a positional task although the imported function accepts no positional arguments. The three agent approval/step-up failures are still part of the owner remediation scope unless corrected in a newer head. This is a producer CI blocker, not a Chat 00 fix; no WS-03-owned test or implementation was edited.

### WS-07 current Phase 4 evidence

- PR #78 (real composition E2E Wave A) head `a6d47132666de964d1e3e6293aa479624b9fdac2`, based on old #75 head `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81`; no exact-head PR workflow run returned. Test suite is authored but not yet verified.
- PR #79 (public Landing browser conformance Wave C) head `123d0d03792e86dc6eeb37767f56e390d3fa6deb`; exact-head run `49502041367` was still in progress at this refresh. Its scope is frontend-only and does not prove integrated backend+frontend E2E.
- PR #78 records Waves B–E dependencies: guest-to-Landing actor resolver, combined frontend/backend candidate, trusted capability registry/policy binding, and composed renderer/voice path. These remain integration dependencies, not approval tasks.

**Disposition:** Phase 7 remains IN PROGRESS / NOT ACCEPTED. Chat 00 CI integration work is implemented, but WS-03 producer CI remains failing and WS-07 Wave A has no exact-head execution yet. Phase 6 remains BLOCKED. Capability execution remains disabled; guest access remains principal-only/fail-closed. No approvals, merges, deployment, security certification or release acceptance are claimed.


## 10. Shared quota concurrency hardening — implementation pending CI

Chat 00 reviewed `consume_shared_rate_limit` and identified a concurrency correctness issue in the existing read path: after an atomic `UPDATE request_count = request_count + 1`, a separate `SELECT request_count` could observe a later concurrent increment. This could over-deny requests that had actually consumed a count within the configured budget (over-throttling), even though it did not permit more than the limit.

Implemented on Chat 00 PR #77:
- The atomic update now uses SQL `RETURNING request_count` and evaluates the count returned by that same incrementing statement.
- The concurrent first-insert collision retry also uses `UPDATE ... RETURNING`.
- Added a PostgreSQL-only test using 80 parallel calls on independent sessions, a limit of 13, an exact accepted-count assertion, and a persisted bucket-count assertion.
- Added a dedicated CI step to run the test against the PostgreSQL service after `alembic upgrade head`.

Current Chat 00 PR #77 head: `ee7eb9cf78a18f01dfbf6ac028c15794423d24b8`; exact-head workflow `49502942253` is queued/in progress at this checkpoint. Do not mark the concurrency finding closed until this exact run passes. The test is gated by `RUN_POSTGRES_RATE_LIMIT_TESTS=1` and asserts that it is actually running on PostgreSQL.

SEC-FIND-001 remains **OPEN / implementation added, CI pending**. Guest-specific WS-06 quota coverage remains a separate dependency and is not inferred from the platform limiter test.


## 11. WS-07 browser CI and latest Chat 00 exact-head runs

- WS-07 PR #79 head `123d0d03792e86dc6eeb37767f56e390d3fa6deb`, exact-head workflow `49502041367`: **SUCCESS** for both backend and frontend jobs. This validates the frontend-only public Landing browser conformance slice on its own Chat 02 branch; it is not a combined Chat 00 backend + Chat 02 frontend application E2E result.
- Chat 00 PR #77 head `ee7eb9cf78a18f01dfbf6ac028c15794423d24b8`, workflow `49502942253`: IN PROGRESS at this checkpoint. Its PostgreSQL multi-connection quota regression and full regression suite are not yet counted as passed.
- Phase 7 governance PR #71 latest head `b4a23893b27dd6a56539455608729a989c52b126`, workflow `49503077516`: IN PROGRESS at this checkpoint. The earlier exact-head workflow `49500791380` passed on the prior head only.
- WS-07 PR #78 Wave A remains unverified: head `a6d47132666de964d1e3e6293aa479624b9fdac2` still targets the prior #75 base. Chat 00 requested synchronization to the new workflow-enabled #75 head in comment `7729293278`; no owner push/synchronization is assumed.


## Chat 00 Phase 7 tooling addendum — 2026-12-15

- Added a repository text-artifact secret scanner at scripts/landing_secret_scan.py. It detects private-key markers, AWS access-key patterns and GitHub token patterns, accepts externally supplied synthetic canaries, and reports only file/line/rule identifiers. It does not print matched credential values.
- Added regression tests for synthetic canary redaction, private-key and token-shape detection, safe placeholders and file-based scans.
- Added a dedicated CI job that builds the frontend with only a public placeholder API origin, then scans frontend source and generated dist artifacts. The workflow has contents: read, disables persisted checkout credentials, and exposes no production secrets.
- Added exact-SHA and production-configuration preflight checks. Production mode is intentionally excluded from untrusted PR CI; it must run only in a protected environment after maintainers configure it.
- Phase 7 PostgreSQL concurrency test follow-up: the previous dedicated test failed because backend/tests/conftest.py intentionally forces the app's global engine to SQLite. Draft PR #89 now constructs a dedicated PostgreSQL engine from TEST_MIGRATION_DATABASE_URL and patches only the security module's session factory for the isolated test. Its exact-head CI is pending; do not close SEC-FIND-001 until that run passes.
- Chat 00 Phase 7–10 implementation tooling is tracked in draft PR #88. Governance tooling tests, secret scan, metadata preflight and documentation gate passed on earlier head 61a97844fe7dde33b0d4c8014aa860e473adf9bd; subsequent frontend bundle scan and expanded tests require a fresh exact-head result.

**Disposition:** Phase 7 remains IN PROGRESS / NOT ACCEPTED. This addendum records concrete tooling, not full route authorization coverage, guest A0 verification, repository-wide SQL/Core isolation, prompt-injection proof, device verification or independent WS-07 security acceptance. Phase 6 remains BLOCKED. No approvals, merges or deployment were performed.
