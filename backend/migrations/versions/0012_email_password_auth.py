"""Add email/password credentials for principal accounts.

Revision ID: 0012_email_password_auth
Revises: 0011_business_proactive_security
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_email_password_auth"
down_revision = "0011_business_proactive_security"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "user_credentials",
        sa.Column("user_id", sa.String(length=64),
                  sa.ForeignKey("user_identities.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email", name="uq_user_credentials_email"),
    )
    op.create_index("ix_user_credentials_email", "user_credentials", ["email"], unique=True)


def downgrade():
    op.drop_index("ix_user_credentials_email", table_name="user_credentials")
    op.drop_table("user_credentials")
