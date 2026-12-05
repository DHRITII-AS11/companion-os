"""Add explicit Daily OS consent and retention metadata.

Revision ID: 0003_daily_activity_privacy
Revises: 0002_daily_activity_events
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_daily_activity_privacy"
down_revision = "0002_daily_activity_events"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "daily_activity_consent",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("analytics_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("retention_days", sa.Integer(), nullable=False, server_default="365"),
        sa.Column("policy_version", sa.String(length=32), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "daily_activity_consent_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("analytics_enabled", sa.Boolean(), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("policy_version", sa.String(length=32), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("daily_activity_consent_history")
    op.drop_table("daily_activity_consent")
