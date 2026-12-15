"""Add one-time guest-to-principal conversion challenges.

Revision ID: 0015_guest_conversion
Revises: 0014_principal_auth
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_guest_conversion"
down_revision = "0014_principal_auth"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    metadata = sa.MetaData()
    # Parent tables are created by earlier revisions. Register lightweight
    # definitions so FK resolution works on both SQLite and PostgreSQL.
    sa.Table("guest_trials", metadata, sa.Column("id", sa.String(64), primary_key=True))
    sa.Table("user_identities", metadata, sa.Column("id", sa.String(64), primary_key=True))
    conversions = sa.Table(
        "guest_trial_conversions",
        metadata,
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("guest_id", sa.String(64), sa.ForeignKey("guest_trials.id", ondelete="CASCADE"), nullable=False),
        sa.Column("principal_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="CASCADE"), nullable=False),
        sa.Column("challenge_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("imported_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("imported_resource_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("principal_id", "idempotency_key", name="uq_guest_conversion_principal_idempotency"),
    )
    conversions.create(bind=bind, checkfirst=True)
    indexes = {item["name"] for item in sa.inspect(bind).get_indexes("guest_trial_conversions")}
    if "ix_guest_conversion_guest_status" not in indexes:
        op.create_index("ix_guest_conversion_guest_status", "guest_trial_conversions", ["guest_id", "status"])
    if "ix_guest_conversion_principal_status" not in indexes:
        op.create_index("ix_guest_conversion_principal_status", "guest_trial_conversions", ["principal_id", "status"])


def downgrade():
    bind = op.get_bind()
    if sa.inspect(bind).has_table("guest_trial_conversions"):
        indexes = {item["name"] for item in sa.inspect(bind).get_indexes("guest_trial_conversions")}
        for name in ("ix_guest_conversion_principal_status", "ix_guest_conversion_guest_status"):
            if name in indexes:
                op.drop_index(name, table_name="guest_trial_conversions")
        op.drop_table("guest_trial_conversions")
