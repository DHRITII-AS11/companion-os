"""Regression tests proving schema drift is detected, not merely logged."""
from pathlib import Path
import os

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.config import settings

from app.schema_drift import assert_schema_in_sync, find_schema_drift

BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def migration_database(tmp_path, monkeypatch):
    url = os.getenv("TEST_MIGRATION_DATABASE_URL") or f"sqlite:///{tmp_path / 'schema-drift.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    engine = create_engine(url)
    with engine.begin() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
            tables = connection.execute(text(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )).scalars().all()
            for table in tables:
                connection.exec_driver_sql(f'DROP TABLE IF EXISTS "{table}"')
        else:
            connection.exec_driver_sql("DROP SCHEMA public CASCADE")
            connection.exec_driver_sql("CREATE SCHEMA public")
    yield config, engine
    engine.dispose()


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
