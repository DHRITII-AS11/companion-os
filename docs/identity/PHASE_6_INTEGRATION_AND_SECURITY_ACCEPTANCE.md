# Chat 06 — Phase 6 Cross-Workstream Integration and Security Verification

**Status:** Implementation, regression coverage and exact-head CI verified. Final approval and external penetration testing remain deferred.
**Branch:** `feat/chat06-phase6-security-integration`
**Base:** Chat 06 Phase 5 guest conversion, including the PostgreSQL migration-order fix.

## 1. Scope

Phase 6 closes the Chat 06 implementation loop across the canonical principal, guest session, guest data, public authentication and guest-conversion layers. It strengthens the API trust-boundary inventory, verifies principal/guest separation, adds Core-DML tenant-isolation regression coverage, and records the identified runtime SQL/Core callsites and cross-workstream contracts.

This phase does not replace Chat 02's onboarding UI or reimplement Chat 03/04/05 domain logic. It validates the server-side identity contract those workstreams must consume.

## 2. Implemented in this phase

- Updated the API route-boundary regression test to recognize guest conversion as a **dual-authentication** route class: `require_guest_conversion_access` plus strict `require_authenticated_principal`.
- Kept ordinary guest trial routes on `require_guest_access`; guest identity is never accepted as a principal.
- Added a regression test proving SQLAlchemy Core bulk `UPDATE` and `DELETE` operations cannot mutate another principal's `Resource` rows when the request session is scoped to the caller.
- Recorded the runtime SQL/Core inventory and separated tenant-owned DML from global maintenance/health operations and migration/test-only SQL.
- Reconciled the Phase 0 proposed sequence with the executed implementation: Phase 3 delivered guest data isolation, Phase 4 public auth, Phase 5 conversion, and Phase 6 security/integration verification.
- Phase 5 PostgreSQL migration ordering was corrected in `0001_initial_schema.py`: all guest tables are excluded from baseline `metadata.create_all` and created only by their ordered migrations (0012, 0013 and 0015).

## 3. Route trust-boundary contract

| Route class | Required server-side boundary |
|---|---|
| Public registration, login, verification and recovery | Explicit public endpoint with shared rate limits, purpose-bound one-time proof where applicable, and generic account-recovery responses |
| Public guest-trial creation | Explicit public endpoint with shared abuse throttling; issues a separate guest session |
| Guest trial status and guest data | `require_guest_access`; guest ID is resolved from the opaque guest token, never from caller-supplied IDs |
| Guest-to-principal conversion | Both `require_guest_conversion_access` and `require_authenticated_principal`; guest proof and principal proof use distinct headers |
| Registered-principal API | Existing `require_local_access` and canonical `UserIdentity` token-version checks |
| Administrative provisioning/token rotation | Master credential only on the dedicated administrative endpoints |
| OAuth/provider callbacks | Provider-specific signed state or HMAC verification; not treated as ordinary anonymous application routes |

The route inventory test recursively inspects FastAPI dependencies. Conversion routes are not misclassified as ordinary guest-only routes: the test requires both independent identity dependencies.

## 4. Tenant isolation controls verified in code/tests

- `PrincipalScopedSession` forces a scoped refresh for identity-map `Session.get` calls on tenant-owned entities.
- `do_orm_execute` applies owner criteria to ORM SELECT/UPDATE/DELETE operations for `Resource`, conversations, memory, workflows, child messages/steps, activity evidence, business ledger entries, notifications and security audit events.
- Shared catalogue `Resource` types are explicitly allowlisted for reads and rejected for ordinary-principal mutation/deletion.
- `before_flush` assigns the active principal to new owner-scoped rows and checks parent ownership for messages/workflow steps.
- Existing tests cover cross-principal ORM reads, identity-map cache switching, shared-catalogue immutability, workspace bootstrap and activity-consent isolation.
- New test covers cross-principal SQLAlchemy Core bulk update/delete.
- Guest trial records are stored in a separate table and accessed only through the resolved guest ID; conversion explicitly binds the guest and principal IDs to the same challenge.

These protections are application-layer controls. They are not a substitute for independent database row-level security or penetration testing.

## 5. Identified runtime SQL/Core callsite inventory

| Runtime module | Identified operation | Tenant/security classification |
|---|---|---|
| `app/security.py` | Atomic `RateLimitBucket` counter increment/insert | Global shared abuse-control ledger; not tenant content |
| `app/proactive.py` | Conditional `Notification` update | Explicit `notification_id + owner_id + status + due time`; principal ORM criteria also apply |
| `app/agent_runtime.py` | Conditional `Resource` updates for plan edits, execution claim and checkpoints | Resource ID/type/state compare-and-swap; principal ORM criteria add owner filter |
| `app/main.py` | Expired `RateLimitBucket` cleanup | Global maintenance table; no principal-owned user data |
| `app/daily_os_intelligence.py` | `ActivityEvent` purge | Explicit `owner_id` predicate per principal retention policy |
| `app/intelligence_hub.py` | `SELECT 1` operations health probe | Read-only connection health check; user resource reads use scoped ORM entities |
| `app/security_ops.py` | Connection-level `SELECT 1` and Alembic revision read | Global readiness diagnostics; audit-event endpoint remains principal-scoped |
| `app/db.py` | SQLite `PRAGMA foreign_keys=ON` | Connection initialization, not application data access |

Migration SQL is separately versioned and intentionally performs schema changes/backfills. Test-only raw SQL is confined to migration fixtures/schema reset and destructive test cleanup. This table records the runtime callsites identified during this phase's repository search; it is not represented as a formal static proof that no dynamic SQL exists anywhere in the repository.

## 6. Cross-workstream integration contract

- **Chat 02 — frontend:** owns signup/verification/login/guest onboarding UI and browser token transport. Conversion calls must send the guest token in `X-Guest-Authorization` and the registered token in `Authorization`; no master credential or caller-supplied identity ID is permitted.
- **Chat 03 — intelligence:** must preserve the distinction between principal context and guest context. Guest memory/retrieval must not inherit registered memory.
- **Chat 04 — voice:** guest voice operations must use guest identity, guest-specific capability policy and quota. A principal session must not silently grant guest trial operations.
- **Chat 05 — capability registry:** remains authoritative for operation-level capability permissions. Guest eligibility and quota enforcement are server-side decisions, not UI visibility flags.
- **Chat 06 — identity:** remains the sole owner of principal/guest identity issuance, public auth, guest lifecycle and conversion protocol.

Phase 6 does not claim those other workstreams' code has been merged or that a combined landing-page browser E2E has passed. Their integration remains a cross-branch acceptance dependency.

## 7. Verification checklist

- [x] Phase 5 conversion trust boundary uses strict principal authentication and separate guest proof.
- [x] Phase 5 challenge is one-time, hashed, expiring, idempotency-key constrained and transactional.
- [x] Phase 5 migration chain passes PostgreSQL integration after the baseline guest-table exclusion fix.
- [x] API route-boundary test recognizes public, guest-only, dual-auth conversion, principal, admin and provider-callback classes.
- [x] Existing principal/guest ownership regression suites retained.
- [x] New Core bulk update/delete tenant-isolation regression added.
- [x] Exact-head backend suite — 351 passed, 4 skipped, 1 warning.
- [x] SQLite migration suite passed; PostgreSQL migration integration — 5 passed.
- [x] Frontend UX contract checks, browser acceptance/accessibility and production build passed.
- [x] Exact-head push run `49568314388` and pull-request run `49568364311` passed on `57b6bf91cab96bff026b7a59ef4f21794106fdbf`.
- [ ] Combined Chat 02 onboarding + Chat 03 intelligence + Chat 04 voice + Chat 05 capability browser E2E on one integrated candidate.
- [ ] Production reverse-proxy trusted-client configuration and end-to-end rate-limit validation.
- [ ] Independent penetration test and final Chat 00/workstream approvals — intentionally deferred until implementation is complete.

## 8. Release limitations

- A passing CI suite demonstrates repository tests, not a third-party security certification.
- The rate limiter keys on the direct ASGI peer IP; deployments behind proxies must configure trusted proxy handling before relying on client-IP attribution.
- Chat 02 currently owns frontend onboarding/token-storage decisions. The Phase 5 backend contract is available, but the combined UI flow is not claimed complete by this workstream.
- Chat 03/04/05 must call the shared guest quota helper before their expensive guest operations; quota policy remains backend-enforced.
- MFA/passkeys, external penetration testing, live SMTP/provider delivery, production proxy validation and cross-workstream E2E remain external release gates.
