"""Require proof of possession for browser recovery-result delivery.

Revision ID: 0014_recovery_poll_secret
Revises: 0013_browser_bound_recovery_handoff
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_recovery_poll_secret"
down_revision = "0013_browser_bound_recovery_handoff"
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("password_recovery_challenges")}
    if "browser_poll_secret_hash" not in columns:
        op.add_column("password_recovery_challenges", sa.Column("browser_poll_secret_hash", sa.String(length=64), nullable=True))

def downgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("password_recovery_challenges")}
    if "browser_poll_secret_hash" in columns:
        op.drop_column("password_recovery_challenges", "browser_poll_secret_hash")
