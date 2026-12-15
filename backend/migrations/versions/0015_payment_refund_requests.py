"""Add durable, owner-scoped payment refund reservations.

Revision ID: 0015_payment_refund_requests
Revises: 0014_null_owner_guard
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_payment_refund_requests"
down_revision = "0014_null_owner_guard"
branch_labels = None
depends_on = None

TABLE_NAME = "payment_refund_requests"
INDEXES = (
    ("ix_payment_refund_owner_payment_status", ["owner_id", "payment_resource_id", "status"]),
    ("ix_payment_refund_requests_owner_id", ["owner_id"]),
    ("ix_payment_refund_requests_payment_resource_id", ["payment_resource_id"]),
)


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if TABLE_NAME not in inspector.get_table_names():
        op.create_table(
            TABLE_NAME,
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("owner_id", sa.String(length=64), nullable=False),
            sa.Column("payment_resource_id", sa.Integer(), nullable=False),
            sa.Column("payment_id", sa.String(length=128), nullable=False),
            sa.Column("idempotency_key", sa.String(length=160), nullable=False),
            sa.Column("amount_minor", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="requested"),
            sa.Column("provider_refund_id", sa.String(length=128), nullable=True),
            sa.Column("provider_status", sa.String(length=24), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.ForeignKeyConstraint(["owner_id"], ["user_identities.id"], name="fk_payment_refund_owner_identity", ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["payment_resource_id"], ["resources.id"], name="fk_payment_refund_resource", ondelete="RESTRICT"),
            sa.UniqueConstraint("owner_id", "idempotency_key", name="uq_payment_refund_owner_idempotency"),
            sa.UniqueConstraint("provider_refund_id", name="uq_payment_refund_provider_id"),
            sa.CheckConstraint("amount_minor > 0", name="ck_payment_refund_amount_positive"),
        )

    # Test fixtures and restored installations may already have the ORM table.
    # Create only missing indexes so migration startup remains idempotent.
    inspector = sa.inspect(bind)
    existing_indexes = {item["name"] for item in inspector.get_indexes(TABLE_NAME)}
    for name, columns in INDEXES:
        if name not in existing_indexes:
            op.create_index(name, TABLE_NAME, columns, unique=False)
            existing_indexes.add(name)


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if TABLE_NAME not in inspector.get_table_names():
        return
    existing_indexes = {item["name"] for item in inspector.get_indexes(TABLE_NAME)}
    for name, _columns in reversed(INDEXES):
        if name in existing_indexes:
            op.drop_index(name, table_name=TABLE_NAME)
    op.drop_table(TABLE_NAME)
