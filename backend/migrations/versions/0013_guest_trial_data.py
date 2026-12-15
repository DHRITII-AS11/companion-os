"""Add guest-owned, allowlisted trial data records.

Revision ID: 0013_guest_trial_data
Revises: 0012_guest_trial_foundation
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_guest_trial_data"
down_revision = "0012_guest_trial_foundation"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    metadata = sa.MetaData()
    # Register the referenced parent table in this migration-local MetaData.
    # It already exists from revision 0012 and must not be created here; the
    # lightweight Table definition lets SQLAlchemy resolve the FK target when
    # compiling guest_trial_records.create() on SQLite and PostgreSQL.
    sa.Table(
        "guest_trials",
        metadata,
        sa.Column("id", sa.String(64), primary_key=True),
    )
    records = sa.Table(
        "guest_trial_records",
        metadata,
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column(
            "guest_id",
            sa.String(64),
            sa.ForeignKey("guest_trials.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("record_type", sa.String(32), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "record_type = 'trial_note'",
            name="ck_guest_trial_records_type",
        ),
    )
    records.create(bind=bind, checkfirst=True)
    existing_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("guest_trial_records")}
    if "ix_guest_trial_records_guest_created" not in existing_indexes:
        op.create_index(
            "ix_guest_trial_records_guest_created",
            "guest_trial_records",
            ["guest_id", "created_at"],
        )


def downgrade():
    bind = op.get_bind()
    if sa.inspect(bind).has_table("guest_trial_records"):
        existing_indexes = {index["name"] for index in sa.inspect(bind).get_indexes("guest_trial_records")}
        if "ix_guest_trial_records_guest_created" in existing_indexes:
            op.drop_index("ix_guest_trial_records_guest_created", table_name="guest_trial_records")
        op.drop_table("guest_trial_records")
