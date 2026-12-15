"""Add separate guest-trial identities, sessions and quota counters.

Revision ID: 0012_guest_trial_foundation
Revises: 0011_business_proactive_security
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_guest_trial_foundation"
down_revision = "0011_business_proactive_security"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    metadata = sa.MetaData()
    guest_trials = sa.Table(
        "guest_trials", metadata,
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("policy_version", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("retention_until", sa.DateTime(timezone=True), nullable=False),
    )
    sessions = sa.Table(
        "guest_sessions", metadata,
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("guest_id", sa.String(64), sa.ForeignKey("guest_trials.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    quotas = sa.Table(
        "guest_quotas", metadata,
        sa.Column("guest_id", sa.String(64), sa.ForeignKey("guest_trials.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("interactions_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("interaction_limit", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    for table in (guest_trials, sessions, quotas):
        table.create(bind=bind, checkfirst=True)
    inspector = sa.inspect(bind)
    existing_indexes = {index["name"] for index in inspector.get_indexes("guest_trials")}
    if "ix_guest_trials_status_expiry" not in existing_indexes:
        op.create_index("ix_guest_trials_status_expiry", "guest_trials", ["status", "expires_at"])
    existing_indexes = {index["name"] for index in inspector.get_indexes("guest_sessions")}
    if "ix_guest_sessions_guest_id" not in existing_indexes:
        op.create_index("ix_guest_sessions_guest_id", "guest_sessions", ["guest_id"])
    if "ix_guest_sessions_guest_expiry" not in existing_indexes:
        op.create_index("ix_guest_sessions_guest_expiry", "guest_sessions", ["guest_id", "expires_at"])


def downgrade():
    op.drop_table("guest_quotas")
    op.drop_table("guest_sessions")
    op.drop_table("guest_trials")
