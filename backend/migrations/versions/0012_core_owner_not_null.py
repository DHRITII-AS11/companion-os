"""Require principal ownership on private core records.

Revision ID: 0012_core_owner_not_null
Revises: 0011_business_proactive_security
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_core_owner_not_null"
down_revision = "0011_business_proactive_security"
branch_labels = None
depends_on = None

TABLES = ("conversations", "memories", "workflows")


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in TABLES:
        if table not in inspector.get_table_names():
            raise RuntimeError(f"Required private table {table} is missing")
        columns = {column["name"]: column for column in sa.inspect(bind).get_columns(table)}
        owner = columns.get("owner_id")
        if owner is None:
            raise RuntimeError(f"{table}.owner_id is missing; refusing to tighten ownership")
        null_count = bind.execute(sa.text(
            f"SELECT COUNT(*) FROM {table} WHERE owner_id IS NULL"
        )).scalar_one()
        if null_count:
            raise RuntimeError(
                f"{table} contains {null_count} ownerless private row(s); repair ownership before upgrading"
            )
        if owner.get("nullable", True):
            with op.batch_alter_table(table) as batch:
                batch.alter_column(
                    "owner_id",
                    existing_type=sa.String(length=64),
                    nullable=False,
                )


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in reversed(TABLES):
        if table not in inspector.get_table_names():
            continue
        columns = {column["name"]: column for column in sa.inspect(bind).get_columns(table)}
        owner = columns.get("owner_id")
        if owner is not None and not owner.get("nullable", True):
            with op.batch_alter_table(table) as batch:
                batch.alter_column(
                    "owner_id",
                    existing_type=sa.String(length=64),
                    nullable=True,
                )
