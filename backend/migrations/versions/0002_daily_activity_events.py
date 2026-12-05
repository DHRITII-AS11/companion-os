"""Normalize Daily OS activity evidence into an indexed event table.

Revision ID: 0002_daily_activity_events
Revises: 0001_initial_schema
"""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, select, text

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
        )
    existing = {item["name"] for item in inspect(bind).get_indexes("daily_activity_events")}
    for name, columns in (
        ("ix_daily_activity_occurred", ["occurred_at"]),
        ("ix_daily_activity_source_type", ["source", "activity_type"]),
        ("ix_daily_activity_outcome", ["outcome"]),
    ):
        if name not in existing:
            op.create_index(name, "daily_activity_events", columns, unique=False)
    # Preserve legacy Resource-backed events during the storage transition.
    if "resources" in inspect(bind).get_table_names():
        rows = bind.execute(text(
            "SELECT id, payload FROM resources WHERE resource_type = 'activity_event' ORDER BY id"
        )).mappings()
        for row in rows:
            payload = row["payload"]
            if isinstance(payload, str):
                import json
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
            except ValueError:
                continue
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            bind.execute(text("""
                INSERT INTO daily_activity_events
                (source, activity_type, action, outcome, skill_tags, duration_seconds,
                 score, difficulty, evidence_ref, occurred_at, recorded_at, schema_version)
                VALUES (:source, :activity_type, :action, :outcome, :skill_tags,
                        :duration_seconds, :score, :difficulty, :evidence_ref,
                        :occurred_at, :recorded_at, :schema_version)
            """), {
                "source": str(payload.get("source", "unknown"))[:48],
                "activity_type": str(payload.get("activity_type", "other"))[:48],
                "action": str(payload.get("action", "legacy_event"))[:100],
                "outcome": str(payload.get("outcome", "completed"))[:32],
                "skill_tags": __import__("json").dumps(payload.get("skill_tags") or []),
                "duration_seconds": payload.get("duration_seconds"),
                "score": payload.get("score"),
                "difficulty": str(payload.get("difficulty", "unknown"))[:24],
                "evidence_ref": payload.get("evidence_ref"),
                "occurred_at": stamp,
                "recorded_at": datetime.fromisoformat(str(payload.get("recorded_at", occurred)).replace("Z", "+00:00")),
                "schema_version": int(payload.get("schema_version", 1)),
            })


def downgrade() -> None:
    op.drop_table("daily_activity_events")
