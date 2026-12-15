"""Add public principal credentials and one-time email action tokens.

Revision ID: 0014_public_principal_credentials
Revises: 0013_guest_trial_data
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_public_principal_credentials"
down_revision = "0013_guest_trial_data"
branch_labels = None
depends_on = None


def _has_index(bind, table_name: str, index_name: str) -> bool:
    if not sa.inspect(bind).has_table(table_name):
        return False
    return index_name in {item["name"] for item in sa.inspect(bind).get_indexes(table_name)}


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    # Test/bootstrap environments may pre-create ORM metadata before running
    # Alembic. Match the idempotent adoption pattern used by prior ownership
    # migrations instead of failing when these exact tables already exist.
    if not inspector.has_table("principal_credentials"):
        op.create_table(
            "principal_credentials",
            sa.Column("user_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("email", sa.String(254), nullable=False),
            sa.Column("password_hash", sa.String(256), nullable=False),
            sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("email", name="uq_principal_credentials_email"),
        )
    if not _has_index(bind, "principal_credentials", "ix_principal_credentials_verified"):
        op.create_index("ix_principal_credentials_verified", "principal_credentials", ["email_verified_at"])

    if not inspector.has_table("email_action_tokens"):
        op.create_table(
            "email_action_tokens",
            sa.Column("id", sa.String(64), primary_key=True),
            sa.Column("user_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False),
            sa.Column("purpose", sa.String(24), nullable=False),
            sa.Column("token_hash", sa.String(64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("token_hash", name="uq_email_action_tokens_hash"),
        )
    if not _has_index(bind, "email_action_tokens", "ix_email_action_user_purpose"):
        op.create_index("ix_email_action_user_purpose", "email_action_tokens", ["user_id", "purpose"])
    if not _has_index(bind, "email_action_tokens", "ix_email_action_expiry"):
        op.create_index("ix_email_action_expiry", "email_action_tokens", ["expires_at"])


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if inspector.has_table("email_action_tokens"):
        indexes = {item["name"] for item in inspector.get_indexes("email_action_tokens")}
        for name in ("ix_email_action_expiry", "ix_email_action_user_purpose"):
            if name in indexes:
                op.drop_index(name, table_name="email_action_tokens")
        op.drop_table("email_action_tokens")
    if inspector.has_table("principal_credentials"):
        indexes = {item["name"] for item in inspector.get_indexes("principal_credentials")}
        if "ix_principal_credentials_verified" in indexes:
            op.drop_index("ix_principal_credentials_verified", table_name="principal_credentials")
        op.drop_table("principal_credentials")
