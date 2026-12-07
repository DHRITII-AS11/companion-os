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
    op.add_column("password_recovery_challenges", sa.Column("browser_public_key", sa.Text(), nullable=True))
    op.add_column("password_recovery_challenges", sa.Column("encrypted_reset_authorization", sa.Text(), nullable=True))
    op.add_column("password_recovery_challenges", sa.Column("handoff_delivered_at", sa.DateTime(timezone=True), nullable=True))

def downgrade():
    op.drop_column("password_recovery_challenges", "handoff_delivered_at")
    op.drop_column("password_recovery_challenges", "encrypted_reset_authorization")
    op.drop_column("password_recovery_challenges", "browser_public_key")
