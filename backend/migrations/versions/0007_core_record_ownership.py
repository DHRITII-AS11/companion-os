"""Scope core conversations, memories and workflows to principals."""
from alembic import op
import sqlalchemy as sa

revision = "0007_core_record_ownership"
down_revision = "0006_platform_resource_ownership"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("conversations", sa.Column("owner_id", sa.String(length=64), nullable=True))
    op.add_column("memories", sa.Column("owner_id", sa.String(length=64), nullable=True))
    op.add_column("workflows", sa.Column("owner_id", sa.String(length=64), nullable=True))
    op.create_index("ix_conversations_owner_id", "conversations", ["owner_id"])
    op.create_index("ix_memories_owner_id", "memories", ["owner_id"])
    op.create_index("ix_workflows_owner_id", "workflows", ["owner_id"])
    bind = op.get_bind()
    for table in ("conversations", "memories", "workflows"):
        bind.execute(sa.text("UPDATE " + table + " SET owner_id='local' WHERE owner_id IS NULL"))

def downgrade():
    op.drop_index("ix_workflows_owner_id", table_name="workflows")
    op.drop_index("ix_memories_owner_id", table_name="memories")
    op.drop_index("ix_conversations_owner_id", table_name="conversations")
    op.drop_column("workflows", "owner_id")
    op.drop_column("memories", "owner_id")
    op.drop_column("conversations", "owner_id")