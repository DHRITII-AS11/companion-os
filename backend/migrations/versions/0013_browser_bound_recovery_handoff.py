"""Bind recovery grants to the requesting browser's ephemeral RSA key.

Revision ID: 0013_browser_bound_recovery_handoff
Revises: 0012_trusted_device_recovery
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_browser_bound_recovery_handoff"
down_revision = "0012_trusted_device_recovery"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    existing = {column["name"] for column in sa.inspect(bind).get_columns("password_recovery_challenges")}
    if "browser_public_key" not in existing:
        op.add_column("password_recovery_challenges", sa.Column("browser_public_key", sa.Text(), nullable=True))
    if "encrypted_reset_authorization" not in existing:
        op.add_column("password_recovery_challenges", sa.Column("encrypted_reset_authorization", sa.Text(), nullable=True))
    if "handoff_delivered_at" not in existing:
        op.add_column("password_recovery_challenges", sa.Column("handoff_delivered_at", sa.DateTime(timezone=True), nullable=True))

def downgrade():
    bind = op.get_bind()
    existing = {column["name"] for column in sa.inspect(bind).get_columns("password_recovery_challenges")}
    for name in ("handoff_delivered_at", "encrypted_reset_authorization", "browser_public_key"):
        if name in existing:
            op.drop_column("password_recovery_challenges", name)
