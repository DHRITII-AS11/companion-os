"""Create the stable internal user identity registry.

Revision ID: 0004_user_identity_registry
Revises: 0003_daily_activity_privacy
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0004_user_identity_registry"
down_revision = "0003_daily_activity_privacy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if "user_identities" not in inspect(bind).get_table_names():
        op.create_table(
            "user_identities",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("handle", sa.String(length=80), nullable=False, unique=True),
            sa.Column("display_name", sa.String(length=120), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
    bind.execute(sa.text(
        "INSERT INTO user_identities (id, handle, display_name, is_active, created_at) "
        "SELECT 'local', 'local', 'Local Companion OS', TRUE, CURRENT_TIMESTAMP "
        "WHERE NOT EXISTS (SELECT 1 FROM user_identities WHERE id = 'local')"
    ))


def downgrade() -> None:
    if "user_identities" in inspect(op.get_bind()).get_table_names():
        op.drop_table("user_identities")
