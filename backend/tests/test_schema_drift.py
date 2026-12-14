"""Regression tests proving schema drift is detected, not merely logged."""
from pathlib import Path

from alembic import command
from sqlalchemy import text

from app.schema_drift import assert_schema_in_sync, find_schema_drift

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _upgrade_to_head(config, engine):
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert_schema_in_sync(connection)


def test_fresh_alembic_head_matches_complete_orm_metadata(migration_database):
    config, engine = migration_database
    _upgrade_to_head(config, engine)


def test_detector_fails_on_unmanaged_database_table(migration_database):
    config, engine = migration_database
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE unexpected_legacy_table (id INTEGER PRIMARY KEY)"))
    with engine.connect() as connection:
        drift = find_schema_drift(connection)
    assert any("Unmanaged database table: unexpected_legacy_table" in item for item in drift)


def test_detector_fails_on_column_added_outside_alembic(migration_database):
    config, engine = migration_database
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE resources ADD COLUMN untracked_schema_probe VARCHAR(24)"))
    with engine.connect() as connection:
        drift = find_schema_drift(connection)
    assert drift, "An untracked database column must be reported as schema drift"


def test_detector_fails_when_orm_table_is_missing_from_database(migration_database):
    config, engine = migration_database
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE rate_limit_buckets"))
    with engine.connect() as connection:
        drift = find_schema_drift(connection)
    assert drift, "A table present in ORM metadata but absent from the DB must be reported"
