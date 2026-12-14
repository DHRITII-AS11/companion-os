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


def upgrade():
    op.create_table(
        "payment_refund_requests",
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
    op.create_index("ix_payment_refund_owner_payment_status", "payment_refund_requests",
                    ["owner_id", "payment_resource_id", "status"], unique=False)
    op.create_index("ix_payment_refund_requests_owner_id", "payment_refund_requests",
                    ["owner_id"], unique=False)
    op.create_index("ix_payment_refund_requests_payment_resource_id", "payment_refund_requests",
                    ["payment_resource_id"], unique=False)


def downgrade():
    op.drop_index("ix_payment_refund_requests_payment_resource_id", table_name="payment_refund_requests")
    op.drop_index("ix_payment_refund_requests_owner_id", table_name="payment_refund_requests")
    op.drop_index("ix_payment_refund_owner_payment_status", table_name="payment_refund_requests")
    op.drop_table("payment_refund_requests")
