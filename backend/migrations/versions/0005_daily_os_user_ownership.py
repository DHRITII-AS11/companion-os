"""Backfill and enforce principal ownership for Daily OS data."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0005_daily_os_user_ownership"
down_revision = "0004_user_identity_registry"
branch_labels = None
depends_on = None


def _columns(bind, table):
    return {column["name"] for column in inspect(bind).get_columns(table)}


def upgrade():
    bind = op.get_bind()
    tables = set(inspect(bind).get_table_names())
    if "owner_id" not in _columns(bind, "resources"):
        op.add_column("resources", sa.Column("owner_id", sa.String(64), nullable=True))
    resource_indexes = {item["name"] for item in inspect(bind).get_indexes("resources")}
    if "ix_resources_owner_id" not in resource_indexes:
        op.create_index("ix_resources_owner_id", "resources", ["owner_id"])
    if "ix_resources_owner_type" not in resource_indexes:
        op.create_index("ix_resources_owner_type", "resources", ["owner_id", "resource_type"])
    bind.execute(sa.text("UPDATE resources SET owner_id='local' WHERE resource_type IN ('learner_profile','learner_goal','daily_recommendation','daily_schedule','activity_event') AND owner_id IS NULL"))

    if "owner_id" not in _columns(bind, "daily_activity_events"):
        bind.exec_driver_sql("ALTER TABLE daily_activity_events ADD COLUMN owner_id VARCHAR(64)")
    bind.execute(sa.text("UPDATE daily_activity_events SET owner_id='local' WHERE owner_id IS NULL"))
    if "ix_daily_activity_owner_occurred" not in {i["name"] for i in inspect(bind).get_indexes("daily_activity_events")}:
        op.create_index("ix_daily_activity_owner_occurred", "daily_activity_events", ["owner_id", "occurred_at"])
    unique_constraints = inspect(bind).get_unique_constraints("daily_activity_events")
    unique_names = {item["name"] for item in unique_constraints}
    owner_key_exists = any(
        set(item.get("column_names") or []) == {"owner_id", "idempotency_key"}
        for item in unique_constraints
    )
    with op.batch_alter_table("daily_activity_events") as batch:
        if "uq_daily_activity_idempotency_key" in unique_names:
            batch.drop_constraint("uq_daily_activity_idempotency_key", type_="unique")
        batch.alter_column("owner_id", existing_type=sa.String(64), nullable=False)
        if not owner_key_exists:
            batch.create_unique_constraint(
                "uq_daily_activity_owner_idempotency_key", ["owner_id", "idempotency_key"]
            )
        foreign_keys = inspect(bind).get_foreign_keys("daily_activity_events")
        if not any(fk.get("constrained_columns") == ["owner_id"] for fk in foreign_keys):
            batch.create_foreign_key(
                "fk_daily_activity_owner_identity", "user_identities", ["owner_id"], ["id"],
                ondelete="RESTRICT",
            )

    if "owner_id" not in _columns(bind, "daily_activity_consent"):
        bind.exec_driver_sql("ALTER TABLE daily_activity_consent ADD COLUMN owner_id VARCHAR(64)")
    bind.execute(sa.text("UPDATE daily_activity_consent SET owner_id='local' WHERE owner_id IS NULL"))
    consent_uniques = inspect(bind).get_unique_constraints("daily_activity_consent")
    consent_owner_unique_exists = any(
        item.get("column_names") == ["owner_id"] for item in consent_uniques
    )
    with op.batch_alter_table("daily_activity_consent") as batch:
        batch.alter_column("owner_id", existing_type=sa.String(64), nullable=False)
        if not consent_owner_unique_exists:
            batch.create_unique_constraint("uq_daily_activity_consent_owner", ["owner_id"])

    if "owner_id" not in _columns(bind, "daily_activity_consent_history"):
        bind.exec_driver_sql("ALTER TABLE daily_activity_consent_history ADD COLUMN owner_id VARCHAR(64)")
    bind.execute(sa.text("UPDATE daily_activity_consent_history SET owner_id='local' WHERE owner_id IS NULL"))
    with op.batch_alter_table("daily_activity_consent_history") as batch:
        batch.alter_column("owner_id", existing_type=sa.String(64), nullable=False)


def downgrade():
    bind = op.get_bind()
    # Remove dependent indexes before SQLite batch recreation drops owner_id.
    for table, names in (
        ("daily_activity_events", ("ix_daily_activity_owner_occurred", "ix_daily_activity_events_owner_id")),
        ("resources", ("ix_resources_owner_type", "ix_resources_owner_id")),
    ):
        if table not in inspect(bind).get_table_names():
            continue
        existing = {item["name"] for item in inspect(bind).get_indexes(table)}
        for name in names:
            if name in existing:
                op.drop_index(name, table_name=table)

    for table in ("daily_activity_consent_history", "daily_activity_consent", "daily_activity_events", "resources"):
        if table not in inspect(bind).get_table_names() or "owner_id" not in _columns(bind, table):
            continue
        with op.batch_alter_table(table) as batch:
            if table == "daily_activity_consent":
                uniques = {item["name"] for item in inspect(bind).get_unique_constraints(table)}
                if "uq_daily_activity_consent_owner" in uniques:
                    batch.drop_constraint("uq_daily_activity_consent_owner", type_="unique")
            if table == "daily_activity_events":
                uniques = {item["name"] for item in inspect(bind).get_unique_constraints(table)}
                if "uq_daily_activity_owner_idempotency_key" in uniques:
                    batch.drop_constraint("uq_daily_activity_owner_idempotency_key", type_="unique")
            batch.drop_column("owner_id")
