"""Add owner-scoped business, proactive and security persistence.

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
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    identity_columns = {column["name"] for column in inspector.get_columns("user_identities")}
    if "token_version" not in identity_columns:
        op.add_column("user_identities", sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"))

    metadata = sa.MetaData()
    # Reference-only table metadata lets the new tables resolve their FK targets;
    # user_identities is created by the earlier identity migration.
    sa.Table("user_identities", metadata, sa.Column("id", sa.String(64), primary_key=True))
    business = sa.Table(
        "business_ledger_entries", metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("entry_type", sa.String(16), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("category", sa.String(48), nullable=False),
        sa.Column("description", sa.String(240), nullable=False),
        sa.Column("source", sa.String(32), nullable=False, server_default="manual"),
        sa.Column("external_ref", sa.String(160), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("owner_id", "source", "external_ref", name="uq_business_ledger_external_ref"),
    )
    sa.Index("ix_business_ledger_entries_owner_id", business.c.owner_id)
    sa.Index("ix_business_ledger_owner_occurred", business.c.owner_id, business.c.occurred_at)

    notifications = sa.Table(
        "notifications", metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_key", sa.String(180), nullable=False),
        sa.Column("category", sa.String(32), nullable=False, server_default="reminder"),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("message", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="scheduled"),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(240), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("owner_id", "event_key", name="uq_notification_owner_event"),
    )
    sa.Index("ix_notifications_owner_id", notifications.c.owner_id)
    sa.Index("ix_notifications_owner_status_due", notifications.c.owner_id, notifications.c.status, notifications.c.scheduled_at)

    audit = sa.Table(
        "security_audit_events", metadata,
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.String(64), sa.ForeignKey("user_identities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("request_id", sa.String(80), nullable=False, unique=True),
        sa.Column("method", sa.String(10), nullable=False),
        sa.Column("route", sa.String(180), nullable=False),
        sa.Column("status_code", sa.Integer(), nullable=False),
        sa.Column("client_fingerprint", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    sa.Index("ix_security_audit_events_owner_id", audit.c.owner_id)
    sa.Index("ix_security_audit_owner_created", audit.c.owner_id, audit.c.created_at)

    buckets = sa.Table(
        "rate_limit_buckets", metadata,
        sa.Column("bucket_key", sa.String(128), primary_key=True),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
    )

    # checkfirst supports both clean Alembic upgrades and application test schemas
    # that are created from the current ORM metadata before startup migrations run.
    for table in (business, notifications, audit, buckets):
        table.create(bind=bind, checkfirst=True)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    for name in ("rate_limit_buckets", "security_audit_events", "notifications", "business_ledger_entries"):
        if inspector.has_table(name):
            op.drop_table(name)
    identity_columns = {column["name"] for column in sa.inspect(bind).get_columns("user_identities")}
    if "token_version" in identity_columns:
        op.drop_column("user_identities", "token_version")
