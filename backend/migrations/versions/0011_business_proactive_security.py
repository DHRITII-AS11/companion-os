"""Add owner-scoped business ledger, notifications and security telemetry.

Revision ID: 0011_business_proactive_security
Revises: 0010_owner_identity_foreign_keys
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_business_proactive_security"
down_revision = "0010_owner_identity_foreign_keys"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_identities", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"))
    op.create_table(
        "business_ledger_entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(length=64), sa.ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("entry_type", sa.String(length=16), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="INR"),
        sa.Column("category", sa.String(length=48), nullable=False),
        sa.Column("description", sa.String(length=240), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="manual"),
        sa.Column("external_ref", sa.String(length=160), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("owner_id", "source", "external_ref", name="uq_business_ledger_external_ref"),
    )
    op.create_index("ix_business_ledger_entries_owner_id", "business_ledger_entries", ["owner_id"])
    op.create_index("ix_business_ledger_owner_occurred", "business_ledger_entries", ["owner_id", "occurred_at"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(length=64), sa.ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_key", sa.String(length=180), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False, server_default="reminder"),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("message", sa.String(length=1000), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="scheduled"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(length=240), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("owner_id", "event_key", name="uq_notification_owner_event"),
    )
    op.create_index("ix_notifications_owner_id", "notifications", ["owner_id"])
    op.create_index("ix_notifications_owner_status_due", "notifications", ["owner_id", "status", "scheduled_at"])

    op.create_table(
        "security_audit_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(length=64), sa.ForeignKey("user_identities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("request_id", sa.String(length=80), nullable=False, unique=True),
        sa.Column("method", sa.String(length=10), nullable=False),
        sa.Column("route", sa.String(length=180), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("client_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_security_audit_events_owner_id", "security_audit_events", ["owner_id"])
    op.create_index("ix_security_audit_owner_created", "security_audit_events", ["owner_id", "created_at"])

    op.create_table(
        "rate_limit_buckets",
        sa.Column("bucket_key", sa.String(length=128), primary_key=True),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("rate_limit_buckets")
    op.drop_column("user_identities", "token_version")
    op.drop_index("ix_security_audit_owner_created", table_name="security_audit_events")
    op.drop_index("ix_security_audit_events_owner_id", table_name="security_audit_events")
    op.drop_table("security_audit_events")
    op.drop_index("ix_notifications_owner_status_due", table_name="notifications")
    op.drop_index("ix_notifications_owner_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_business_ledger_owner_occurred", table_name="business_ledger_entries")
    op.drop_index("ix_business_ledger_entries_owner_id", table_name="business_ledger_entries")
    op.drop_table("business_ledger_entries")
