"""Index principal ownership lookups for consent history.

Revision ID: 0013_activity_consent_owner_index
Revises: 0012_core_owner_not_null
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_activity_consent_owner_index"
down_revision = "0012_core_owner_not_null"
branch_labels = None
depends_on = None

INDEX_NAME = "ix_daily_activity_consent_history_owner_id"


def upgrade():
    bind = op.get_bind()
    if "daily_activity_consent_history" not in sa.inspect(bind).get_table_names():
        raise RuntimeError("daily_activity_consent_history is missing")
    existing = {item["name"] for item in sa.inspect(bind).get_indexes("daily_activity_consent_history")}
    if INDEX_NAME not in existing:
        op.create_index(INDEX_NAME, "daily_activity_consent_history", ["owner_id"], unique=False)


def downgrade():
    bind = op.get_bind()
    if "daily_activity_consent_history" not in sa.inspect(bind).get_table_names():
        return
    existing = {item["name"] for item in sa.inspect(bind).get_indexes("daily_activity_consent_history")}
    if INDEX_NAME in existing:
        op.drop_index(INDEX_NAME, table_name="daily_activity_consent_history")
