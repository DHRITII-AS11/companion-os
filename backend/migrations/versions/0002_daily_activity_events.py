"""Normalize Daily OS activity evidence into an indexed event table.

Revision ID: 0002_daily_activity_events
Revises: 0001_initial_schema
"""
from datetime import datetime, timezone
import json

from alembic import op
import sqlalchemy as sa
from sqlalchemy import MetaData, Table, inspect, select

revision = "0002_daily_activity_events"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    if "daily_activity_events" not in inspector.get_table_names():
        op.create_table(
            "daily_activity_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("source", sa.String(length=48), nullable=False),
            sa.Column("activity_type", sa.String(length=48), nullable=False),
            sa.Column("action", sa.String(length=100), nullable=False),
            sa.Column("outcome", sa.String(length=32), nullable=False),
            sa.Column("skill_tags", sa.JSON(), nullable=False),
            sa.Column("duration_seconds", sa.Integer(), nullable=True),
            sa.Column("score", sa.Float(), nullable=True),
            sa.Column("difficulty", sa.String(length=24), nullable=False, server_default="unknown"),
            sa.Column("evidence_ref", sa.String(length=160), nullable=True),
            sa.Column("idempotency_key", sa.String(length=160), nullable=True),
            sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("schema_version", sa.Integer(), nullable=False, server_default="1"),
            sa.UniqueConstraint("idempotency_key", name="uq_daily_activity_idempotency_key"),
        )

    existing = {item["name"] for item in inspect(bind).get_indexes("daily_activity_events")}
    for name, columns in (
        ("ix_daily_activity_occurred", ["occurred_at"]),
        ("ix_daily_activity_source_type", ["source", "activity_type"]),
        ("ix_daily_activity_outcome", ["outcome"]),
    ):
        if name not in existing:
            op.create_index(name, "daily_activity_events", columns, unique=False)

    # Backfill each legacy row independently. A partially populated normalized
    # table must not cause the remaining legacy evidence to be skipped.
    if "resources" not in inspect(bind).get_table_names():
        return

    metadata = MetaData()
    resources = Table("resources", metadata, autoload_with=bind)
    events = Table("daily_activity_events", metadata, autoload_with=bind)
    rows = bind.execute(
        select(resources.c.id, resources.c.payload)
        .where(resources.c.resource_type == "activity_event")
        .order_by(resources.c.id)
    ).mappings()

    for row in rows:
        idempotency_key = f"legacy-resource:{row['id']}"
        already_backfilled = bind.execute(
            select(events.c.id).where(events.c.idempotency_key == idempotency_key).limit(1)
        ).scalar_one_or_none()
        if already_backfilled is not None:
            continue

        payload = row["payload"]
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except (TypeError, ValueError):
                continue
        payload = payload or {}
        occurred = payload.get("occurred_at")
        if not occurred:
            continue
        try:
            stamp = datetime.fromisoformat(str(occurred).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            continue
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)

        recorded = payload.get("recorded_at") or occurred
        try:
            recorded_stamp = datetime.fromisoformat(str(recorded).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            recorded_stamp = stamp
        if recorded_stamp.tzinfo is None:
            recorded_stamp = recorded_stamp.replace(tzinfo=timezone.utc)

        bind.execute(events.insert().values(
            source=str(payload.get("source", "unknown"))[:48],
            activity_type=str(payload.get("activity_type", "other"))[:48],
            action=str(payload.get("action", "legacy_event"))[:100],
            outcome=str(payload.get("outcome", "completed"))[:32],
            skill_tags=payload.get("skill_tags") or [],
            duration_seconds=payload.get("duration_seconds"),
            score=payload.get("score"),
            difficulty=str(payload.get("difficulty", "unknown"))[:24],
            evidence_ref=payload.get("evidence_ref"),
            idempotency_key=idempotency_key,
            occurred_at=stamp,
            recorded_at=recorded_stamp,
            schema_version=int(payload.get("schema_version", 1)),
        ))


def downgrade() -> None:
    """Remove the normalized event store; legacy Resource rows remain intact."""
    bind = op.get_bind()
    if "daily_activity_events" not in inspect(bind).get_table_names():
        return
    existing = {item["name"] for item in inspect(bind).get_indexes("daily_activity_events")}
    for name in (
        "ix_daily_activity_occurred",
        "ix_daily_activity_source_type",
        "ix_daily_activity_outcome",
        "ix_daily_activity_events_occurred_at",
    ):
        if name in existing:
            op.drop_index(name, table_name="daily_activity_events")
    op.drop_table("daily_activity_events")
