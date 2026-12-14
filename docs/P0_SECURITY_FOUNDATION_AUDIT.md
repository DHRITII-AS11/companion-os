# P0 Security & Foundation Audit — COS-01 / COS-18

**Audit state:** in progress; no security-complete claim. CI verification recorded for the reviewed feature-branch changes.  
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
| SEC-P0-03 | Medium | Provisioning previously committed the identity before Academy/workspace bootstrap. | Closed in feature branch: atomic provisioning and rollback regression test passed in GitHub Actions run 49302208806. |
| SEC-P0-04 | Medium | Concurrent scheduler instances and rolling startup could duplicate notification delivery or incorrectly recover active media renders. | Notification delivery already uses conditional database compare-and-swap claims and a stale-worker regression test. Media recovery now uses a six-hour persisted start-time lease and leaves recent/malformed jobs untouched; added a regression test for a still-active render. Remaining long-running distributed jobs still need an external durable worker/lease service before horizontal scale-out. |
| SEC-P0-05 | Medium | Generic owner assignment and ORM filters do not guarantee a new domain model is automatically included in the scoped entity registry. | Registry guard passed in GitHub Actions run 49302208806. Keep the guard mandatory for future model changes. |
| SEC-P0-06 | Medium | Reviewer access uses a static ID allowlist. This is an explicit authorization boundary, but it has no role lifecycle/administrative audit workflow. | Document operational rotation and test empty/malformed allowlists; introduce managed roles only if product scope requires it. |

## Changes made during this audit\n\n- Principal provisioning now creates the identity and learner-owned Academy/workspace starter records in one SQLAlchemy transaction. On any bootstrap exception, the session rolls back and the principal does not remain partially provisioned.\n- `seed_academy` and `seed_personal_workspace` retain their existing commit-by-default behavior for existing callers, while supporting `commit=False` for atomic composition.\n- Added `backend/tests/test_auth_principals.py::test_principal_provisioning_rolls_back_identity_when_academy_seed_fails`.\n- Added `backend/tests/test_tenant_scope_registry.py` to fail when owner-bearing models drift from the tenant-scope policy; it passed in CI.\n- Opened draft PR #31 targeting `main`; no merge performed.\n\n
## Raw SQL, engine and internal-session call-site classification

Repository code search was performed for `exec_driver_sql`, `engine.connect`, `SessionLocal()` and textual SQL execution. This is a source-level inventory, not a substitute for dynamic testing or a full security assessment.

| Call site | Classification | Boundary / required control |
|---|---|---|
| `app/security_ops.py::readiness_status` | System-level readiness probe | Uses fixed, constant SQL only (`SELECT 1`, Alembic revision lookup); route is principal-authenticated. Does not read tenant content. |
| `app/main.py` lifespan startup seed | Trusted startup/system operation | Runs migrations and shared catalogue seed before serving requests; must remain unavailable to request-controlled inputs. |
| `app/security.py` rate-limit counter | System-level shared limiter | Uses ORM update on `RateLimitBucket`, a deliberately ownerless infrastructure table; key is a one-way hash of client key and fixed window. Never place user content or bearer tokens in the bucket key. |
| `app/academy_evidence.py` reviewer queue/file/review | Privileged reviewer operation | Every route calls `reviewer(principal)` before opening the unscoped review session. Authorization is an explicit principal-ID allowlist. Added a regression test covering queue, file and review denial for non-reviewers; it passed in CI. |
| `app/character_studio/service.py` media worker | Principal-scoped background work | Sets `db.info["principal_id"] = owner_id` before loading or mutating the job. Worker must derive owner_id from persisted job metadata, not untrusted task arguments. |
| `backend/migrations/**` | Schema migration | Fixed migration statements and table/column names; migration engine is trusted administrative code, not request-path data access. |
| `backend/tests/**` | Test harness | Direct connections and SQL are limited to test schema creation, migration assertions and fixture setup. Not production request code. |

No application feature code was found using a dynamic raw SQL string or arbitrary engine connection in the search results reviewed. SQLAlchemy ORM queries remain subject to the principal-scoped session criteria; raw SQL and direct Core connections are outside those criteria and require an explicit system/reviewer boundary.

## Existing regression coverage located

- `backend/tests/test_stage2_authentication.py`: staging fail-closed behavior, tenant API isolation, master-token restriction, inactive principal revocation, character asset isolation and API route auth coverage.
- `backend/tests/test_core_principal_isolation.py`: Conversation, Memory, Workflow and child isolation.
- `backend/tests/test_resource_principal_isolation.py`: owned/shared/orphan Resource isolation, identity-map protection, shared immutability, bulk mutation protection and bootstrap ownership.
- `backend/tests/test_security.py`: production configuration, token signing/expiry/tamper and streaming request size checks.
- `backend/tests/test_academy_content.py`: reviewer allowlist denial and review workflow coverage.

## P0 completion blockers

- SEC-P0-01, SEC-P0-02 and SEC-P0-06 remain open or require further operational closure. SEC-P0-04 has been hardened for the current single-user, in-app notification/media scope; a general distributed worker platform remains deferred.
- SEC-P0-03 is closed in the feature branch; SEC-P0-05 is verified by CI.
- The raw SQL/Core/engine inventory is a targeted source-level review, not a formal exhaustive static-analysis proof.
- GitHub Actions run `49302208806` completed successfully for both backend and frontend jobs. Backend compile, Docker sandbox isolation, scanned-PDF OCR, backend tests, SQLite migration suite and PostgreSQL migration integration all passed; frontend UX contract, browser acceptance/accessibility tests and production build all passed.
- Production secrets, provider credentials, database TLS, deployment, backup restore, Docker/media runtimes and independent penetration testing are external release gates.
- COS-02 through COS-05 end-to-end acceptance journeys remain separate P0 blockers.

Do not report P0 complete until all blockers are closed with repeatable evidence. A passing unit suite alone is not a production security certification.


## Latest verification record

- Commit: `6ee0fe7e397502de879bf0a076bddff083588c1a`.
- GitHub Actions run: `49302208806` — backend and frontend jobs both completed with `success`.
- Additional reviewer negative-path regression covers review queue, evidence file download and review submission for a principal not present in the reviewer allowlist.
- The run validates the feature-branch CI suite; it does not establish production deployment, external provider credentials, distributed scheduler safety, independent penetration testing or P0 ecosystem completion.


## Media-worker recovery hardening

A startup recovery path previously marked every running media job failed, which could interrupt a render still active on another application instance during a rolling deployment. Recovery now requires a valid persisted `started_at` older than six hours; recent jobs and legacy jobs without a valid timestamp are left untouched for manual inspection. Regression coverage now checks stale jobs are recovered per principal while a recent active job remains running. The in-app notification scheduler independently uses conditional database claims, with stale-worker concurrency coverage in `backend/tests/test_phases_11_14.py`.


## Platform account administration

The master-credential boundary now exposes non-secret principal inventory (`GET /api/v1/auth/principals`) and principal activation/deactivation (`PATCH /api/v1/auth/principals/{handle}/status`). Status transitions increment `token_version`, invalidating previously issued sessions; the reserved `local` identity cannot be disabled through this endpoint. Both routes require a strong master API token distinct from the principal signing secret and are explicitly classified by the API route-auth coverage test. Account lifecycle regression coverage verifies listing, deactivation, token rejection, reactivation and protection of the reserved identity. Reviewer authorization remains a separate explicit `ACADEMY_REVIEWER_IDS` allowlist and still requires operational rotation controls.

Master-only cross-principal audit visibility is now available at `GET /api/v1/security/admin-audit`. It reuses the strong, distinct master-credential validator and exposes only bounded request metadata (owner ID, method, route, status, request ID, truncated client fingerprint and timestamp), never request bodies or credentials. Regression coverage checks that principal credentials cannot access it and that master account-administration requests appear in the audit stream.


## Shared Academy catalogue write boundary

A further request-path audit found that `POST /api/v1/academy/courses/catalog/seed` previously required only an ordinary principal session while setting the session-level `allow_shared_resource_seed` capability. Although the operation only materialized the known starter catalogue, this allowed any authenticated learner to trigger global shared-catalogue writes. The route now requires the strong master credential through the same validator used by platform account administration. The narrowly scoped session capability is always removed in a `finally` block, including when catalogue materialization raises. Regression coverage verifies ordinary learner access is denied and master-authorized seeding remains idempotent.

This closes the request authorization gap for this specific shared-catalogue operation; it does not close the broader raw SQL/system-session audit or the remaining P0 acceptance journeys.


## Intelligence Hub persistence and context isolation

Intelligence Hub persistence now applies recursive credential-key rejection to all new Resource writes in its shared helper and to in-place graph-node, graph-edge and memory-metadata updates. Regression coverage rejects provider API keys/client secrets in graph metadata and project-artifact metadata. A two-principal API test verifies that the unified context endpoint returns only the caller's memories, project resources, conversations and workflows. This adds coverage for the composed Intelligence surface; it does not establish that every P0 ecosystem acceptance journey is complete.
