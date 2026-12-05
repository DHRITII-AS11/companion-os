"""Exercise the complete Alembic chain against fresh and populated databases.

Set TEST_MIGRATION_DATABASE_URL to run the same tests against PostgreSQL in CI.
"""
from pathlib import Path
import os

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text

from app.config import settings


BACKEND_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def migration_database(tmp_path, monkeypatch):
    url = os.getenv("TEST_MIGRATION_DATABASE_URL")
    if not url:
        url = f"sqlite:///{tmp_path / 'migration.db'}"
    monkeypatch.setattr(settings, "database_url", url)
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    # A clean database is required for each migration scenario.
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


def test_fresh_database_upgrade_and_downgrade_round_trip(migration_database):
    config, engine = migration_database
    command.upgrade(config, "head")
    with engine.connect() as connection:
        tables = set(connection.execute(text(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )).scalars()) if connection.dialect.name == "sqlite" else set(
            connection.execute(text(
                "SELECT tablename FROM pg_tables WHERE schemaname='public'"
            )).scalars()
        )
    assert {"daily_activity_events", "daily_activity_consent", "daily_activity_consent_history"} <= tables
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_populated_legacy_database_backfills_events_once(migration_database):
    config, engine = migration_database
    command.upgrade(config, "0001_initial_schema")
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO resources (resource_type, title, status, payload, created_at, updated_at) "
            "VALUES (:kind, :title, :status, :payload, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ), {
            "kind": "activity_event",
            "title": "legacy event",
            "status": "recorded",
            "payload": '{"source":"academy","activity_type":"lesson","action":"lesson_completed",'
                       '"outcome":"completed","skill_tags":["python"],'
                       '"occurred_at":"2026-01-01T12:00:00+00:00"}',
        })
    command.upgrade(config, "head")
    with engine.connect() as connection:
        count = connection.execute(text("SELECT COUNT(*) FROM daily_activity_events")).scalar_one()
        assert count == 1
        event = connection.execute(text(
            "SELECT source, activity_type, action FROM daily_activity_events"
        )).one()
        assert tuple(event) == ("academy", "lesson", "lesson_completed")
    # A database adopted with an existing normalized event must not replay the
    # legacy Resource row on subsequent upgrade attempts.
    command.downgrade(config, "0001_initial_schema")
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM daily_activity_events")).scalar_one() == 1
