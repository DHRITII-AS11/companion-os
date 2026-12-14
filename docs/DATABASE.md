# Database

Default SQLite file: `backend/companion_os.db`. Set `DATABASE_URL` to a SQLAlchemy PostgreSQL URL after installing the relevant driver.

Tables: `resources` (typed module records), `conversations`, `messages`, `memories`, `workflows`, `workflow_steps`. Local development uses SQLAlchemy `create_all` for first-run setup. Versioned Alembic migration support is included under `backend/migrations`; production startup deliberately skips `create_all` and requires `alembic upgrade head` before deployment. PostgreSQL uses the declared `psycopg[binary]` driver and a `postgresql+psycopg://...` SQLAlchemy URL. Back up the database before migrations or moving the project.

Additional durable records:
- `payment_webhook_events`: provider event inbox with a primary-key event ID to enforce webhook idempotency.
- `resources` records with type `payment`, `payment_subscription` and `assessment`: one-time order/payment/refund state, subscription lifecycle state, and coding challenge assessment results respectively.

The webhook event table is created by SQLAlchemy `create_all` for local installations. Production still requires Alembic migrations and an operational backup/restore process.


## Alembic schema-drift verification

The ORM metadata is the schema contract. CI applies the complete Alembic chain to disposable SQLite and PostgreSQL databases, then compares the live database with `Base.metadata`.

Run the check from `backend/` after upgrading the target database:

```bash
alembic upgrade head
python scripts/check_schema_drift.py
```

The check fails when:
- the database is not at the single current Alembic head;
- a mapped table or column is missing or has a mismatched type, nullability, index, or constraint;
- a database table exists without a corresponding ORM mapping.

The checker intentionally does not compare server defaults yet: most ORM defaults are Python-side defaults, and treating those as equivalent to database-side defaults would create misleading drift reports. Add a matching `server_default` to ORM metadata before enabling server-default comparison.

The CI regression suite also injects an unmanaged table, an untracked column, and a missing mapped table to prove that each drift class fails detection. PostgreSQL runs the same migration and drift tests on a disposable service database.


## Production backup and restore

PostgreSQL custom-format backup and restore are implemented in `scripts/backup-postgres.sh` and `scripts/restore-postgres.sh`. Backups are written atomically with SHA-256 sidecars and restrictive permissions; restore verifies the checksum before applying changes and requires an exact target-database confirmation. The restore operation is transactional.

Run the real PostgreSQL round-trip and tamper-rejection drill with:

```sh
bash scripts/test-postgres-backup-restore.sh
```

The drill is part of GitHub Actions against a disposable PostgreSQL service. It proves the repository scripts work with PostgreSQL; operators must still configure protected off-host storage, encryption, access controls, retention and recurring production restore drills. See [Production Operations](PRODUCTION_OPERATIONS.md#postgresql-backup-and-recovery) for the runbook.


## Concurrent PostgreSQL transaction verification (DB-03)

The PostgreSQL-only suite in `backend/tests/test_postgres_concurrency.py` uses independent pooled connections and real concurrent transactions. It verifies:

- Atomic `INSERT ... ON CONFLICT DO UPDATE` increments do not lose writes under contention.
- Concurrent retries for one unique idempotency key produce exactly one inserted row.
- A competing `UPDATE` waits on a held `SELECT ... FOR UPDATE` row lock and observes the lock holder's committed value.
- A constraint failure rolls back earlier writes in the same transaction.

Run it against a disposable PostgreSQL database (not SQLite):

```bash
cd backend
TEST_POSTGRES_CONCURRENCY_DATABASE_URL='postgresql+psycopg://USER:PASSWORD@HOST:5432/companion_test' \
  python -m pytest -q -rs tests/test_postgres_concurrency.py
```

The dedicated CI step runs this suite against PostgreSQL 16 after applying the current Alembic head. The tests create uniquely named temporary tables and drop them afterward. They validate PostgreSQL transaction semantics; they do not substitute for the separate payment/refund and notification-specific concurrency acceptance tests.


## Nullable ownership audit (DB-05)

`resources.owner_id` remains nullable only because platform-shared records exist. The reviewed shared resource allowlist is:

- `course`, `lesson`, `feed_item`, `challenge`
- `intel_item`, `integration`, `knowledge_document`

Every other resource type must have an owner. Alembic revision `0014_null_owner_guard` backfills legacy ownerless private resource rows to the reserved `local` principal and adds database constraint `ck_resources_null_owner_shared_type`. The constraint rejects any new ownerless row outside the allowlist, including writes that bypass the ORM.

The only other nullable `owner_id` is `security_audit_events.owner_id`. It intentionally uses `ON DELETE SET NULL` so minimal security metadata survives principal deletion and can represent unauthenticated requests; it contains no request bodies, tokens or passwords.

Run the audit after migrations:

```bash
cd backend
alembic upgrade head
python scripts/check_nullable_ownership.py
python -m pytest -q tests/test_nullable_ownership.py tests/test_schema_migrations.py
```

CI runs the audit against SQLite and PostgreSQL. Any unreviewed nullable owner column, unapproved ownerless resource type, missing database check constraint or incorrect security-audit foreign-key action fails the gate.


## PostgreSQL row-level security evaluation (DB-06)

The PostgreSQL RLS proof-of-concept is in `backend/tests/test_postgres_rls_evaluation.py`. It creates an isolated table and a separate `NOBYPASSRLS`, non-owner role, then proves:

- Tenant reads see only the active principal's rows plus explicitly shared catalogue rows.
- Cross-principal updates/deletes affect zero rows.
- Insert and update policies reject foreign ownership and tenant attempts to create ownerless shared rows.
- Missing principal context fails closed for private rows while shared catalogue reads remain available.
- Policies read a transaction-local `app.principal_id` setting, avoiding principal leakage through pooled connections.

**Deployment decision: RLS is evaluated, not yet enabled on production application tables.** The current application startup applies Alembic migrations and serves requests through the same `DATABASE_URL`. If that credential owns the tables, PostgreSQL's table-owner RLS bypass makes ordinary `ENABLE ROW LEVEL SECURITY` ineffective; `FORCE ROW LEVEL SECURITY` would also block migration and privileged maintenance operations unless those run under a distinct owner/BYPASSRLS role. Enabling policies without separating those roles would create a misleading security boundary or break startup/maintenance.

Before production rollout, introduce a dedicated non-owner `NOBYPASSRLS` runtime role, a separate migration-owner credential, and an explicit audited maintenance role. The runtime session hook must set `app.principal_id` with transaction-local `set_config(..., true)` before tenant SQL. Only then should RLS be enabled and forced on every private table, with a reviewed policy for shared catalogue reads. CI runs the isolated RLS proof-of-concept against PostgreSQL 16; it does not claim that production RLS is active.
