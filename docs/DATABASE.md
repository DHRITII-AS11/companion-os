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
