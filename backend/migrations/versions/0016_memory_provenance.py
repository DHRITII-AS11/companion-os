"""Add provenance and update timestamps to saved memories.

Revision ID: 0016_memory_provenance
Revises: 0015_payment_refund_requests

The initial schema is also used to bootstrap empty databases from current ORM
metadata. Consequently, these columns may already exist when this revision runs.
Only add missing columns so fresh installs and partially upgraded databases both
converge safely on the same schema.
"""
from alembic import op
import sqlalchemy as sa


revision = "0016_memory_provenance"
down_revision = "0015_payment_refund_requests"
branch_labels = None
depends_on = None


_COLUMNS = (
    ("source_type", sa.Column(
        "source_type", sa.String(length=32), nullable=False,
        server_default="user_explicit",
    )),
    ("source_ref", sa.Column("source_ref", sa.String(length=240), nullable=True)),
    ("confidence", sa.Column(
        "confidence", sa.Float(), nullable=False, server_default="1.0"
    )),
    ("updated_at", sa.Column(
        "updated_at", sa.DateTime(timezone=True), nullable=False,
        server_default=sa.func.now(),
    )),
)


def upgrade():
    bind = op.get_bind()
    existing = {column["name"] for column in sa.inspect(bind).get_columns("memories")}
    for name, column in _COLUMNS:
        if name not in existing:
            op.add_column("memories", column)


def downgrade():
    bind = op.get_bind()
    existing = {column["name"] for column in sa.inspect(bind).get_columns("memories")}
    for name, _column in reversed(_COLUMNS):
        if name in existing:
            op.drop_column("memories", name)
