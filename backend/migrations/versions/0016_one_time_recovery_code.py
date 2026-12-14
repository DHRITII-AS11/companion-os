"""Add one-time standalone password recovery code verifier.

Revision ID: 0016_one_time_recovery_code
Revises: 0015_emergency_access_recovery
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_one_time_recovery_code"
down_revision = "0015_emergency_access_recovery"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("account_credentials")}
    if "recovery_code_hash" not in columns:
        op.add_column("account_credentials", sa.Column("recovery_code_hash", sa.String(length=64), nullable=True))


def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("account_credentials")}
    if "recovery_code_hash" in columns:
        op.drop_column("account_credentials", "recovery_code_hash")
