"""Backfill private Character Studio records into principal ownership."""
from alembic import op
import sqlalchemy as sa

revision = "0009_character_owner_backfill"
down_revision = "0008_resource_owner_backfill"
branch_labels = None
depends_on = None

PRIVATE_TYPES = [
    "character", "character_project", "skill_refresh", "integration", "notification",
    "knowledge_graph_node", "knowledge_graph_edge", "learning_evidence", "reminder",
    "memory_metadata", "project", "project_forge", "engineering_project",
]

def upgrade():
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE resources SET owner_id='local' "
            "WHERE owner_id IS NULL AND resource_type IN :types"
        ).bindparams(sa.bindparam("types", expanding=True)),
        {"types": PRIVATE_TYPES},
    )

def downgrade():
    bind = op.get_bind()
    bind.execute(
        sa.text(
            "UPDATE resources SET owner_id=NULL "
            "WHERE owner_id='local' AND resource_type IN :types"
        ).bindparams(sa.bindparam("types", expanding=True)),
        {"types": PRIVATE_TYPES},
    )
