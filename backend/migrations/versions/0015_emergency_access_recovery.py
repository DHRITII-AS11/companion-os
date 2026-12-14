"""Add private DOB verifier and emergency access/manual recovery cases.

Revision ID: 0015_emergency_access_recovery
Revises: 0014_recovery_poll_secret
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_emergency_access_recovery"
down_revision = "0014_recovery_poll_secret"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns("account_credentials")}
    if "date_of_birth_hash" not in columns:
        op.add_column("account_credentials", sa.Column("date_of_birth_hash", sa.String(length=64), nullable=True))
    if "emergency_access_code_hash" not in columns:
        op.add_column("account_credentials", sa.Column("emergency_access_code_hash", sa.String(length=64), nullable=True))
    if "emergency_recovery_cases" not in sa.inspect(bind).get_table_names():
        op.create_table(
            "emergency_recovery_cases",
            sa.Column("id", sa.String(length=64), primary_key=True),
            sa.Column("owner_id", sa.String(length=64), sa.ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False),
            sa.Column("statement", sa.Text(), nullable=False),
            sa.Column("emergency_code_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("browser_public_key", sa.Text(), nullable=False),
            sa.Column("browser_poll_secret_hash", sa.String(length=64), nullable=False),
            sa.Column("encrypted_reset_authorization", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("handoff_delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("reviewer_id", sa.String(length=120), nullable=True),
            sa.Column("decision_note", sa.String(length=500), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_emergency_recovery_cases_owner_id", "emergency_recovery_cases", ["owner_id"])


def downgrade():
    bind = op.get_bind()
    if "emergency_recovery_cases" in sa.inspect(bind).get_table_names():
        op.drop_index("ix_emergency_recovery_cases_owner_id", table_name="emergency_recovery_cases")
        op.drop_table("emergency_recovery_cases")
    columns = {column["name"] for column in sa.inspect(bind).get_columns("account_credentials")}
    if "emergency_access_code_hash" in columns:
        op.drop_column("account_credentials", "emergency_access_code_hash")
    if "date_of_birth_hash" in columns:
        op.drop_column("account_credentials", "date_of_birth_hash")
