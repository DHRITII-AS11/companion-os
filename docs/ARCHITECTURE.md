# Companion OS Architecture

## Runtime topology

```text
Browser (React + TypeScript + Vite + Three.js)
  ├─ Personal AI Kernel / Companion
  ├─ Academy / Knowledge Library
  ├─ Daily OS / Growth
  ├─ Engineering Arena / Lab / Project Forge
  ├─ Creator Studio / Character Studio
  ├─ Intelligence Hub / Agents
  ├─ Business / Billing / Notifications
  └─ Settings / Security Operations
                 │ HTTPS REST /api/v1
                 ▼
           FastAPI application
  ├─ Authentication and principal resolution
  ├─ Request validation, size limits, security headers
  ├─ Domain routers and application services
  ├─ Approval-first agent/tool runtime
  ├─ Scheduler and proactive notification processing
  ├─ External adapters (OAuth, publishing, Razorpay, AI)
  └─ Readiness, audit and shared rate-limit services
                 │ SQLAlchemy + Alembic
                 ▼
        SQLite (local) / PostgreSQL (production)
```

## Backend boundaries

- `config.py` owns environment-backed configuration and production validation.
- `db.py` owns engine construction, Alembic-managed schema access, request-scoped sessions and ORM-level principal ownership filtering.
- `models.py` defines persistent records. Private records are principal-scoped; only explicitly classified catalogue/feed resources may be shared.
- `security.py` validates master/principal bearer credentials, resolves the active principal, enforces request ownership context, rejects credential-like generic payload fields and applies rate limiting.
- `main.py` composes middleware, routers, startup migration/readiness behavior, seed data and the proactive scheduler.
- Domain modules own their API contracts and transactional business logic. Activity evidence is emitted within source-domain transactions where instrumented.
- External adapters are credential-gated. Model output, generated artifacts and user feedback do not independently certify correctness or mastery.

## Frontend boundaries

- `App.tsx` composes navigation and top-level workflows.
- `api.ts` centralizes API base URL, bearer token handling, request IDs, timeouts and error normalization.
- Feature components call domain APIs; persisted backend records remain the source of truth.
- `Companion3D.tsx` provides a procedural fallback and loads GLB assets with Three.js. The fallback is not the final authored character asset.
- Browser local storage is used for local preferences and the selected bearer token. It is not a secure secret store for the master provisioning credential.

## Identity and data scope

Companion OS is specified as a personal growth environment, not a general-purpose multi-user SaaS. The backend nevertheless uses a stable principal identity and explicit owner scope for protected user data. The legacy installation maps to the reserved `local` principal. Daily OS evidence, goals, schedules, recommendations and derived models are consent- and principal-scoped. Do not infer that every future domain integration, collaboration feature or external workflow is automatically safe for arbitrary multi-tenant use; verify ownership and cross-principal isolation for each new record type.

Only deliberately classified shared catalogue/feed resources are readable without an owner. Unknown ownerless resource types fail closed in authenticated request context.

## Persistence and migrations

- Alembic is the authoritative schema migration mechanism.
- Production startup/readiness must agree with the repository migration head.
- SQLite is for local development and migration compatibility tests; production requires PostgreSQL with TLS.
- Domain writes and their evidence events should share one transaction where possible.
- Webhook/event identifiers, idempotency keys and scheduler materialization keys prevent duplicate processing where explicitly implemented.

## Reliability and external execution

- Production request throttling uses database-backed fixed-window counters shared across application workers and fails closed when unavailable.
- The proactive scheduler is enabled in production configuration. A single application process runs the current scheduler loop; distributed durable workers/leases are not claimed.
- Engineering code execution is Docker-gated and must not fall back to host execution. Real Docker runtime validation remains a release check.
- OAuth tokens are encrypted at rest. Provider callbacks use signed, expiring, one-time state. Live app approval and publishing remain external prerequisites.
- Notifications currently persist and deliver in-app. External push, email and SMS adapters are not claimed.
- Backup scripts use PostgreSQL client tools. Backups must be stored off-host and restore-tested in an isolated database.

## Verification boundary

Repository CI verifies backend tests, SQLite migration tests, PostgreSQL migration integration and frontend build. It does not verify production credentials, provider account approval, target-machine Docker/Blender/FFmpeg execution, real-browser accessibility, external monitoring, disaster recovery or independent penetration testing. Track those separately in `docs/PLATFORM_COMPLETION_AUDIT.md`.
