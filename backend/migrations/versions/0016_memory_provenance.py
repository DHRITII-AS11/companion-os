"""Add provenance and update timestamps to saved memories.

Revision ID: 0016_memory_provenance
Revises: 0015_payment_refund_requests
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_memory_provenance"
down_revision = "0015_payment_refund_requests"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("memories", sa.Column(
        "source_type", sa.String(length=32), nullable=False, server_default="user_explicit"
    ))
    op.add_column("memories", sa.Column("source_ref", sa.String(length=240), nullable=True))
    op.add_column("memories", sa.Column(
        "confidence", sa.Float(), nullable=False, server_default="1.0"
    ))
    op.add_column("memories", sa.Column(
        "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ))


def downgrade():
    op.drop_column("memories", "updated_at")
    op.drop_column("memories", "confidence")
    op.drop_column("memories", "source_ref")
    op.drop_column("memories", "source_type")
