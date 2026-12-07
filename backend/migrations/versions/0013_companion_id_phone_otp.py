"""Add Companion ID, encrypted phone credentials and OTP challenges.

Revision ID: 0013_companion_id_phone_otp
Revises: 0012_email_password_auth
"""
from alembic import op
import sqlalchemy as sa
revision = "0013_companion_id_phone_otp"
down_revision = "0012_email_password_auth"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("user_credentials") as batch:
        batch.alter_column("email", existing_type=sa.String(length=254), nullable=True)
        batch.add_column(sa.Column("companion_id", sa.String(length=24), nullable=True))
        batch.add_column(sa.Column("phone_ciphertext", sa.String(length=512), nullable=True))
        batch.add_column(sa.Column("phone_lookup", sa.String(length=64), nullable=True))
        batch.add_column(sa.Column("phone_verified_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_unique_constraint("uq_user_credentials_companion_id", ["companion_id"])
        batch.create_unique_constraint("uq_user_credentials_phone_lookup", ["phone_lookup"])
        batch.create_index("ix_user_credentials_companion_id", ["companion_id"])
        batch.create_index("ix_user_credentials_phone_lookup", ["phone_lookup"])
    op.create_table("auth_otp_challenges",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("user_id", sa.String(length=64), sa.ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(length=24), nullable=False),
        sa.Column("otp_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reset_token_hash", sa.String(length=64), nullable=True),
        sa.Column("reset_expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_auth_otp_challenges_user_id", "auth_otp_challenges", ["user_id"])
    op.create_index("ix_auth_otp_user_purpose_created", "auth_otp_challenges", ["user_id", "purpose", "created_at"])

def downgrade():
    op.drop_table("auth_otp_challenges")
    with op.batch_alter_table("user_credentials") as batch:
        batch.drop_index("ix_user_credentials_phone_lookup")
        batch.drop_index("ix_user_credentials_companion_id")
        batch.drop_constraint("uq_user_credentials_phone_lookup", type_="unique")
        batch.drop_constraint("uq_user_credentials_companion_id", type_="unique")
        batch.drop_column("phone_verified_at")
        batch.drop_column("phone_lookup")
        batch.drop_column("phone_ciphertext")
        batch.drop_column("companion_id")
        batch.alter_column("email", existing_type=sa.String(length=254), nullable=False)
