"""Enforce identity referential integrity for all principal-owned records.

Revision ID: 0010_owner_identity_foreign_keys
Revises: 0009_character_owner_backfill
"""
from alembic import op
import sqlalchemy as sa

revision = "0010_owner_identity_foreign_keys"
down_revision = "0009_character_owner_backfill"
branch_labels = None
depends_on = None

OWNED_TABLES = (
    "resources",
    "daily_activity_events",
    "conversations",
    "memories",
    "workflows",
    "daily_activity_consent",
    "daily_activity_consent_history",
)


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_tables = set(inspector.get_table_names())
    if "user_identities" not in existing_tables:
        raise RuntimeError("user_identities must exist before ownership constraints are applied")

    for table in OWNED_TABLES:
        if table not in existing_tables:
            continue
        columns = {column["name"] for column in sa.inspect(bind).get_columns(table)}
        if "owner_id" not in columns:
            raise RuntimeError(f"{table}.owner_id is missing; refusing to enforce incomplete ownership")

        orphan_count = bind.execute(sa.text(
            f"SELECT COUNT(*) FROM {table} AS owned "
            "LEFT JOIN user_identities AS identity ON identity.id = owned.owner_id "
            "WHERE owned.owner_id IS NOT NULL AND identity.id IS NULL"
        )).scalar_one()
        if orphan_count:
            raise RuntimeError(
                f"{table} contains {orphan_count} owner_id value(s) without a matching user identity"
            )

        foreign_keys = sa.inspect(bind).get_foreign_keys(table)
        if any(fk.get("constrained_columns") == ["owner_id"]
               and fk.get("referred_table") == "user_identities"
               and fk.get("referred_columns") == ["id"] for fk in foreign_keys):
            continue

        with op.batch_alter_table(table) as batch:
            batch.create_foreign_key(
                f"fk_{table}_owner_identity",
                "user_identities",
                ["owner_id"],
                ["id"],
                ondelete="RESTRICT",
            )


def downgrade():
    bind = op.get_bind()
    for table in reversed(OWNED_TABLES):
        if table not in sa.inspect(bind).get_table_names():
            continue
        foreign_keys = sa.inspect(bind).get_foreign_keys(table)
        name = next((
            fk.get("name") for fk in foreign_keys
            if fk.get("constrained_columns") == ["owner_id"]
            and fk.get("referred_table") == "user_identities"
            and fk.get("name")
        ), None)
        if name:
            with op.batch_alter_table(table) as batch:
                batch.drop_constraint(name, type_="foreignkey")
