# Database

Default SQLite file: `backend/companion_os.db`. Set `DATABASE_URL` to a SQLAlchemy PostgreSQL URL after installing the relevant driver.

Tables: `resources` (typed module records), `conversations`, `messages`, `memories`, `workflows`, `workflow_steps`. Local development uses SQLAlchemy `create_all` for first-run setup. Versioned Alembic migration support is included under `backend/migrations`; production startup deliberately skips `create_all` and requires `alembic upgrade head` before deployment. PostgreSQL uses the declared `psycopg[binary]` driver and a `postgresql+psycopg://...` SQLAlchemy URL. Back up the database before migrations or moving the project.

Additional durable records:
- `payment_webhook_events`: provider event inbox with a primary-key event ID to enforce webhook idempotency.
- `resources` records with type `payment`, `payment_subscription` and `assessment`: one-time order/payment/refund state, subscription lifecycle state, and coding challenge assessment results respectively.

The webhook event table is created by SQLAlchemy `create_all` for local installations. Production still requires Alembic migrations and an operational backup/restore process.
