"""Add core-record ownership while safely adopting schemas that already contain it.

The initial schema is generated from current ORM metadata, so fresh databases may
already have owner_id. Older deployed databases may not. This revision supports both.
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_core_record_ownership"
down_revision = "0006_platform_resource_ownership"
branch_labels = None
depends_on = None

TABLES = ("conversations", "memories", "workflows")


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in TABLES:
        columns = {column["name"] for column in inspector.get_columns(table)}
        if "owner_id" not in columns:
            op.add_column(table, sa.Column("owner_id", sa.String(length=64), nullable=True))
        indexes = {index["name"] for index in sa.inspect(bind).get_indexes(table)}
        index_name = f"ix_{table}_owner_id"
        if index_name not in indexes:
            op.create_index(index_name, table, ["owner_id"])
        bind.execute(sa.text(f"UPDATE {table} SET owner_id='local' WHERE owner_id IS NULL"))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for table in reversed(TABLES):
        indexes = {index["name"] for index in inspector.get_indexes(table)}
        index_name = f"ix_{table}_owner_id"
        if index_name in indexes:
            op.drop_index(index_name, table_name=table)
        columns = {column["name"] for column in sa.inspect(bind).get_columns(table)}
        if "owner_id" in columns:
            op.drop_column(table, "owner_id")
