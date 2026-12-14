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

# Identity registry is created in the baseline because foundational owner
# foreign keys require its referenced table to exist on PostgreSQL. Revision
# 0004 remains responsible for seeding/adopting the legacy local principal.
# Other tables have dedicated versioned migrations and stay out of this base.
LATER_MIGRATIONS = {
    "daily_activity_events",
    "daily_activity_consent",
    "daily_activity_consent_history",
    "business_ledger_entries",
    "notifications",
    "security_audit_events",
    "rate_limit_buckets",
    "payment_refund_requests",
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
