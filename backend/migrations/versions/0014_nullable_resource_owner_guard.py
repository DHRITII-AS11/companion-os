"""Constrain nullable resource ownership to explicitly shared platform data.

Revision ID: 0014_nullable_resource_owner_guard
Revises: 0013_consent_owner_idx
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_nullable_resource_owner_guard"
down_revision = "0013_consent_owner_idx"
branch_labels = None
depends_on = None

SHARED_RESOURCE_TYPES = (
    "course",
    "lesson",
    "feed_item",
    "challenge",
    "intel_item",
    "integration",
    "knowledge_document",
)
CONSTRAINT_NAME = "ck_resources_null_owner_shared_type"


def upgrade():
    bind = op.get_bind()
    tables = set(sa.inspect(bind).get_table_names())
    if "resources" not in tables or "user_identities" not in tables:
        raise RuntimeError("resources and user_identities must exist before nullable ownership is constrained")

    local_exists = bind.execute(
        sa.text("SELECT 1 FROM user_identities WHERE id = 'local'")
    ).first()
    if local_exists is None:
        raise RuntimeError("The reserved local principal is missing; refusing to reassign legacy private resources")

    # Default-deny: every ownerless resource not explicitly classified as shared
    # is legacy private data and is adopted by the existing local principal.
    bind.execute(
        sa.text(
            "UPDATE resources SET owner_id = 'local' "
            "WHERE owner_id IS NULL AND resource_type NOT IN :shared_types"
        ).bindparams(sa.bindparam("shared_types", expanding=True)),
        {"shared_types": list(SHARED_RESOURCE_TYPES)},
    )

    remaining = bind.execute(
        sa.text(
            "SELECT resource_type, COUNT(*) FROM resources "
            "WHERE owner_id IS NULL GROUP BY resource_type"
        )
    ).all()
    unexpected = [kind for kind, _count in remaining if kind not in SHARED_RESOURCE_TYPES]
    if unexpected:
        raise RuntimeError(
            "Unclassified ownerless resource types remain: " + ", ".join(sorted(unexpected))
        )

    checks = {
        item.get("name")
        for item in sa.inspect(bind).get_check_constraints("resources")
    }
    if CONSTRAINT_NAME not in checks:
        with op.batch_alter_table("resources") as batch:
            batch.create_check_constraint(
                CONSTRAINT_NAME,
                "owner_id IS NOT NULL OR resource_type IN "
                "('course', 'lesson', 'feed_item', 'challenge', 'intel_item', 'integration', 'knowledge_document')",
            )


def downgrade():
    bind = op.get_bind()
    checks = {
        item.get("name")
        for item in sa.inspect(bind).get_check_constraints("resources")
    }
    if CONSTRAINT_NAME in checks:
        with op.batch_alter_table("resources") as batch:
            batch.drop_constraint(CONSTRAINT_NAME, type_="check")
    # Deliberately retain ownership backfills: downgrading must not make private
    # rows ownerless again or undo the security repair.
