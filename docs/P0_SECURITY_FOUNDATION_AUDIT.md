# P0 Security & Foundation Audit — COS-01 / COS-18

**Audit state:** in progress; no security-complete claim.  
**Reviewed ref:** feature branch source at the time of audit.  
**Scope:** authentication boundaries, ORM isolation, system sessions, review privilege, production configuration and operational readiness.

## Verified existing controls

1. `require_local_access` requires a known active principal, verifies signed tokens with issuer/audience/time bounds and checks token-version revocation. Master `API_TOKEN` is rejected as a normal user session outside development/test.
2. Production validation requires strong distinct master/principal secrets, explicit HTTPS CORS origins, explicit trusted hosts, PostgreSQL TLS, bounded request/upload limits and scheduler configuration.
3. `PrincipalScopedSession.get` forces scoped SELECTs for owned entities to prevent identity-map cache reuse across principals.
4. ORM criteria scope Resource, Conversation, Memory, Workflow, Message, WorkflowStep, ActivityEvent, consent/history, BusinessLedgerEntry, Notification and SecurityAuditEvent. Resource bulk update/delete uses owner-only criteria; shared catalogue resources are read-only.
5. `before_flush` assigns missing owners and validates Message/WorkflowStep parent ownership.
6. A route-coverage test asserts every `/api/v1` route has `require_local_access` in its dependency tree, except explicit master-token/OAuth/webhook boundaries.
7. Instructor evidence review is guarded by the explicit `ACADEMY_REVIEWER_IDS` allowlist. Reviewer sessions intentionally have broad read scope only after this role check; ordinary learner sessions cannot enter those routes.
8. Scheduler and media worker internal sessions set an explicit principal context before private resource access. Rate-limit counters use a separate system session and system-level table.

## Findings and required closure

| ID | Severity | Finding | Closure evidence |
|---|---|---|---|
| SEC-P0-01 | High | ORM filters do not protect arbitrary raw SQL, Core table statements, direct engine connections or code that opens a system session without an explicit principal. Existing reviewed raw SQL examples include readiness probes and aggregate health checks; a repository-wide exhaustive scan is still required. | Static scan plus route-by-route review of all SQL/Core/engine access; tests proving tenant context for every private data path. |
| SEC-P0-02 | High | Several internal `SessionLocal()` paths deliberately bypass request dependencies. They appear to be reviewer, scheduler, media worker, rate limiter, startup seed and test-only paths. | Each call site must have an explicit trust-boundary classification and negative tests; no generic unscoped internal helper should be exposed to feature code. |
| SEC-P0-03 | Medium | Provisioning previously committed the identity before Academy/workspace bootstrap. | Refactored seed helpers to support caller-owned transactions; provisioning now flushes identity, seeds Academy and workspace, and commits once. Added rollback regression coverage for Academy-seed failure. Pending CI execution. |
| SEC-P0-04 | Medium | Current in-process scheduler is not a distributed worker/lease system. Multiple app instances can process due notifications concurrently. | Preserve single-instance production constraint or add database-backed claiming/leases and concurrency tests before horizontal scaling. |
| SEC-P0-05 | Medium | Generic owner assignment and ORM filters do not guarantee a new domain model is automatically included in the scoped entity registry. | Added `backend/tests/test_tenant_scope_registry.py` to fail when an owner-bearing model is omitted from the declared scope set. CI execution is still required. |
| SEC-P0-06 | Medium | Reviewer access uses a static ID allowlist. This is an explicit authorization boundary, but it has no role lifecycle/administrative audit workflow. | Document operational rotation and test empty/malformed allowlists; introduce managed roles only if product scope requires it. |

## Changes made during this audit\n\n- Principal provisioning now creates the identity and learner-owned Academy/workspace starter records in one SQLAlchemy transaction. On any bootstrap exception, the session rolls back and the principal does not remain partially provisioned.\n- `seed_academy` and `seed_personal_workspace` retain their existing commit-by-default behavior for existing callers, while supporting `commit=False` for atomic composition.\n- Added `backend/tests/test_auth_principals.py::test_principal_provisioning_rolls_back_identity_when_academy_seed_fails`.\n- Added `backend/tests/test_tenant_scope_registry.py` to fail when owner-bearing models drift from the tenant-scope policy.\n- Opened draft PR #31 targeting `main`; no merge performed.\n\n## Existing regression coverage located

- `backend/tests/test_stage2_authentication.py`: staging fail-closed behavior, tenant API isolation, master-token restriction, inactive principal revocation, character asset isolation and API route auth coverage.
- `backend/tests/test_core_principal_isolation.py`: Conversation, Memory, Workflow and child isolation.
- `backend/tests/test_resource_principal_isolation.py`: owned/shared/orphan Resource isolation, identity-map protection, shared immutability, bulk mutation protection and bootstrap ownership.
- `backend/tests/test_security.py`: production configuration, token signing/expiry/tamper and streaming request size checks.
- `backend/tests/test_academy_content.py`: reviewer allowlist denial and review workflow coverage.

## P0 completion blockers

- SEC-P0-01 through SEC-P0-04 remain open.
- SEC-P0-05 has a regression guard committed; it is not closed until CI proves the guard passes.
- Full raw SQL/Core/engine call-site inventory has not been completed.
- Exact candidate-commit CI status has not been demonstrated by this audit.
- Production secrets, provider credentials, database TLS, deployment, backup restore, Docker/media runtimes and independent penetration testing are external release gates.
- COS-02 through COS-05 end-to-end acceptance journeys remain separate P0 blockers.

Do not report P0 complete until all blockers are closed with repeatable evidence. A passing unit suite alone is not a production security certification.
