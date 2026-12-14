"""Create the foundational Companion OS schema.

Revision ID: 0001_initial_schema
Revises:
"""
import sqlalchemy as sa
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
}


def _foundational_metadata():
    """Clone baseline tables without FKs whose principal table is added in 0004.

    The ownership FKs are installed by revision 0010 after user_identities
    exists. Emitting them in the initial CREATE TABLE statements would make a
    clean PostgreSQL upgrade fail because the identity table is intentionally
    owned by a later migration.
    """
    metadata = sa.MetaData()
    source_tables = [
        table for name, table in Base.metadata.tables.items()
        if name not in LATER_MIGRATIONS
    ]
    tables = [table.to_metadata(metadata) for table in source_tables]
    for table in tables:
        for foreign_key in list(table.foreign_key_constraints):
            if any(
                element.target_fullname == "user_identities.id"
                for element in foreign_key.elements
            ):
                table.constraints.remove(foreign_key)
    return metadata, tables


def upgrade() -> None:
    metadata, tables = _foundational_metadata()
    metadata.create_all(bind=op.get_bind(), tables=tables)


def downgrade() -> None:
    metadata, tables = _foundational_metadata()
    metadata.drop_all(bind=op.get_bind(), tables=list(reversed(tables)))
