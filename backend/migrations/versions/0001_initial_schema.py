"""Create the foundational Companion OS schema.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
from app.db import Base
from app import models  # noqa: F401 - register all ORM metadata

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

# These tables have dedicated versioned migrations. Keeping them out of the
# baseline prevents a fresh upgrade from pre-creating objects that later
# revisions must create, while create_all still adopts older local schemas.
LATER_MIGRATIONS = {
    "daily_activity_events",
    "daily_activity_consent",
    "daily_activity_consent_history",
    "user_identities",
    "business_ledger_entries",
    "notifications",
    "security_audit_events",
    "rate_limit_buckets",
    # These credential tables depend on user_identities from a later migration.
    "principal_credentials",
    "email_action_tokens",
    # Guest tables have ordered, dedicated migrations. In particular, the
    # conversion table references user_identities, created in revision 0004.
    "guest_trials",
    "guest_sessions",
    "guest_quotas",
    "guest_trial_records",
    "guest_trial_conversions",
}


def upgrade() -> None:
    foundational_tables = [
        table for name, table in Base.metadata.tables.items()
        if name not in LATER_MIGRATIONS
    ]
    Base.metadata.create_all(bind=op.get_bind(), tables=foundational_tables)


def downgrade() -> None:
    foundational_tables = [
        table for name, table in Base.metadata.tables.items()
        if name not in LATER_MIGRATIONS
    ]
    Base.metadata.drop_all(bind=op.get_bind(), tables=list(reversed(foundational_tables)))
