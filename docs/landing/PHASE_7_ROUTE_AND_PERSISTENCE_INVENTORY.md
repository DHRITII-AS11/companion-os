# Phase 7 — Source Route and Persistence Callsite Inventory

**Audit date:** 2026-12-15  
**Disposition:** PARTIAL INVENTORY / NOT AN AUTHORIZATION MATRIX  
**Inspected candidate:** `feat/chat00-phase6-ws03-composition-integration-v4`  
**Composition candidate SHA:** `0cdf58296f1dc2fb24a4734e1c6cbee3b703fc81` (recorded prior candidate; verify current branch head before integration testing)

## Scope and method

This inventory was generated from source inspection of:
- `backend/app/main.py`
- `backend/app/db.py`
- `backend/app/security.py`
- `backend/app/landing/orchestration/router.py`

It records route decorators and visible persistence entry points in those four files only. `main.py` includes multiple independently-owned routers; their internal route decorators are not enumerated here. Therefore the list below is **not** the complete FastAPI application route set and does not certify authorization for included routers. A route decorator alone does not establish dependency coverage; endpoint signatures and dependencies must be reviewed individually.

## A. Route declarations directly found

### Composition-root routes — `backend/app/main.py` (54 decorators)

| Method | Path |
|---|---|
| GET | `/health` |
| GET | `/ready` |
| GET | `/api/v1/status` |
| GET | `/api/v1/resources/{resource_type}` |
| POST | `/api/v1/resources/{resource_type}` |
| PATCH | `/api/v1/resources/{resource_type}/{resource_id}` |
| DELETE | `/api/v1/resources/{resource_type}/{resource_id}` |
| POST | `/api/v1/kernel/chat` |
| GET | `/api/v1/kernel/conversations` |
| GET | `/api/v1/kernel/conversations/{conversation_id}` |
| GET | `/api/v1/memory` |
| POST | `/api/v1/memory` |
| PATCH | `/api/v1/memory/{memory_id}` |
| DELETE | `/api/v1/memory/{memory_id}` |
| GET | `/api/v1/memory/search` |
| GET | `/api/v1/agents` |
| POST | `/api/v1/missions` |
| POST | `/api/v1/missions/{mission_id}/run` |
| GET | `/api/v1/missions/{mission_id}` |
| GET | `/api/v1/missions` |
| GET | `/api/v1/academy/paths` |
| GET | `/api/v1/academy/paths/{path_id}` |
| GET | `/api/v1/academy/skills/{skill_id}` |
| POST | `/api/v1/academy/skills/{skill_id}/stages/{stage}/complete` |
| POST | `/api/v1/academy/skills/{skill_id}/assess` |
| POST | `/api/v1/academy/skills/{skill_id}/submit` |
| POST | `/api/v1/academy/skills/{skill_id}/review` |
| GET | `/api/v1/academy/journey.md` |
| POST | `/api/v1/academy/generate-lesson` |
| POST | `/api/v1/daily/generate` |
| GET | `/api/v1/analytics` |
| GET | `/api/v1/analytics/growth` |
| GET | `/api/v1/intelligence/technology` |
| GET | `/api/v1/integrations/github/connect` |
| GET | `/api/v1/integrations/github/callback` |
| GET | `/api/v1/integrations/github/status` |
| POST | `/api/v1/integrations/github/publish-journey` |
| GET | `/api/v1/integrations/{provider}/connect` |
| GET | `/api/v1/integrations/{provider}/callback` |
| GET | `/api/v1/integrations/{provider}/status` |
| DELETE | `/api/v1/integrations/{provider}/disconnect` |
| GET | `/api/v1/payments/razorpay/orders` |
| POST | `/api/v1/payments/razorpay/orders` |
| POST | `/api/v1/payments/razorpay/subscriptions` |
| POST | `/api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel` |
| GET | `/api/v1/payments/razorpay/subscriptions` |
| POST | `/api/v1/payments/razorpay/verify` |
| POST | `/api/v1/payments/razorpay/{order_id}/refunds` |
| POST | `/api/v1/payments/razorpay/webhook` |
| POST | `/api/v1/engineering/run-python` |
| GET | `/api/v1/engineering/challenges` |
| POST | `/api/v1/engineering/challenges/{challenge_id}/assess` |
| POST | `/api/v1/academy/tutor/feedback` |
| GET | `/api/v1/implementation` |

### Landing router declarations — `backend/app/landing/orchestration/router.py` (9 decorators)

| Method | Path | Source-observed boundary |
|---|---|---|
| GET | `/session` | `Depends(require_local_access)`; principal extraction |
| POST | `/conversations` | `Depends(require_local_access)`; actor-bound creation |
| GET | `/conversations/{conversation_id}` | principal dependency; owner-filtered lookup |
| POST | `/conversations/{conversation_id}/tasks` | principal dependency; owner-bound task admission; shared quota |
| GET | `/tasks/{task_id}` | principal dependency; owned-task lookup |
| POST | `/tasks/{task_id}/cancel` | principal dependency; owner-bound conditional transition |
| GET | `/tasks/{task_id}/events` | principal dependency; ownership checked before SSE response |
| POST | `/tasks/{task_id}/approvals/{approval_id}` | principal dependency; explicit 409 denial because no approval issuer is enabled |
| GET | `/capabilities` | no principal dependency in this handler; returns an empty item list only |

**Important:** The `/capabilities` handler is deliberately public and returns an empty list. This is not capability authorization; invocation remains unavailable/fail-closed. Preserve this behavior unless a separately versioned contract and security review authorize a change.

## B. Composition and execution paths observed

| Path | Source location | Observed behavior | Remaining assurance |
|---|---|---|---|
| Application startup | `main.py` lifespan | Production settings validated; Alembic upgrade; platform/companion/academy seeding; interrupted media-render recovery per principal. | Verify every recovery path and new Landing task recovery hook on the exact integrated candidate. |
| Periodic scheduler | `main.py:scheduler_loop` | Enumerates active identities and sets `db.info["principal_id"]` around each principal's proactive notification processing; maintenance deletes old rate-limit buckets. | Prove exceptions cannot leak actor context across iterations; inspect all called service functions and their raw SQL. |
| Request limiter | `main.py:security_boundary_middleware` | Production calls DB-backed `consume_shared_rate_limit`; non-production uses process-local limiter; errors fail closed with 503. | Multi-connection PostgreSQL concurrency and guest-specific quota evidence remain outstanding. |
| Security audit | `main.py:security_boundary_middleware` | Mutating `/api/v1/` requests attempt to append a redacted metadata event with request ID, method, route, status and hashed client fingerprint. | Verify owner context, retention/access policy and failure alerting; no claim that logs/traces/artifacts have passed secret-canary scanning. |
| Landing task worker | `router.py:_process_task` | Sets explicit principal context; conditional owner-bound state transitions; retrieval/synthesis; failure state persisted. | Current WS-03 exact-head test failures block acceptance; verify task recovery and multi-worker behavior. |
| Landing event stream | `router.py:stream_task_events` | Preauthorizes owner before returning stream; reopens owner-scoped session for each poll. | Verify cancellation/disconnect, replay boundaries and cross-principal negative tests on integrated candidate. |

## C. Direct persistence/engine callsites found in inspected files

This is a targeted callsite inventory, not a complete repository-wide search.

| File | Callsite | Classification | Review note |
|---|---|---|---|
| `backend/app/db.py` | `create_engine(settings.database_url, **opts)` | Engine creation | Review environment-specific connect options and TLS configuration. |
| `backend/app/db.py` | SQLite connect listener executes `PRAGMA foreign_keys=ON` | Driver-level SQL | SQLite-only setup, not tenant data access. |
| `backend/app/db.py` | `SessionLocal.do_orm_execute` | ORM interception | Owner criteria applied to enumerated mapped entities; not proof for Core/raw SQL. |
| `backend/app/db.py` | `SessionLocal.before_flush` | ORM write validation | Parent/owner validation; direct engine writes bypass this hook. |
| `backend/app/main.py` | scheduler `db.execute(delete(RateLimitBucket)...)` | SQLAlchemy Core DML | Global maintenance predicate is time-based; validate intended global scope and service role. |
| `backend/app/main.py` | `SessionLocal()` in scheduler/startup/audit middleware | Direct session creation | Explicit principal context is set in scheduler and per-principal media recovery; audit session records request metadata. |
| `backend/app/security.py` | `db.execute(...)` in shared rate limiter | SQLAlchemy Core DML | Atomic counter path; PostgreSQL concurrent first-insert/multi-connection test still required. |
| `backend/app/landing/orchestration/router.py` | `db.execute(update(Resource)...)` for claim/finalize/fail/cancel | SQLAlchemy Core DML | Each inspected transition includes resource ID/type, owner ID and expected state/version predicates. |

A full repository-wide search for `text(`, `exec_driver_sql`, `engine.connect`, direct `engine.begin`, raw cursor use, ad-hoc `Session(` construction and all ORM/Core bulk operations remains required. The four inspected files cannot establish absence elsewhere.

## D. Exit gaps retained

1. Expand route inventory to every included router and every mounted application; record method, dependency chain, actor kind, access tier, owner predicate, mutation/effect and negative test.
2. Complete repository-wide raw SQL/Core/direct-engine and bulk-DML inventory; review every callsite for tenant predicate and trusted actor context.
3. Inspect all background tasks, workers, schedulers, startup recovery, exports, SSE and retrieval with actor propagation.
4. Obtain WS-06 guest opaque-token lifecycle, A0 deny matrix and quota evidence; do not infer guest security from principal controls.
5. Obtain WS-03 current exact-head green backend suite and prompt-injection/retrieval/capability denial evidence.
6. Obtain WS-04 transcript confirmation/provenance and physical-device evidence; WS-05 trusted metadata-only projection evidence.
7. Obtain WS-07 exact-head independent conformance/security/E2E run against a pinned candidate.
8. Add PostgreSQL multi-connection shared-quota race tests and secret-canary scanning across runtime/CI surfaces.
9. Close or formally risk-accept all findings only after evidence and final disposition.

**Disposition:** This inventory narrows the source-inspection gap but does not complete the route authorization matrix or prove Phase 7 exit criteria. Phase 6 remains BLOCKED. Phase 7 remains IN PROGRESS / NOT ACCEPTED.
