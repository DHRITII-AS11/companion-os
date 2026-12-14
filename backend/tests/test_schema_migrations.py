"""Fresh-install regression coverage for the Alembic chain and tenant FKs."""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Resource


def test_fresh_alembic_upgrade_enforces_owner_identity_references(tmp_path, monkeypatch):
    backend_root = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "fresh-companion.db"
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{database_path}")

    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "migrations"))
    command.upgrade(config, "0013_consent_owner_idx")

    # Simulate legacy data that predates the nullable-owner guard. SQLite's
    # per-connection pragma allows this one migration fixture to bypass the
    # metadata-created check until the upgrade has repaired the row.
    legacy_engine = create_engine(f"sqlite:///{database_path}")
    with legacy_engine.begin() as connection:
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=ON")
        connection.execute(text(
            "INSERT INTO resources (owner_id, resource_type, title, status, payload, created_at, updated_at) "
            "VALUES (NULL, 'career_profile', 'Legacy private profile', 'active', '{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO resources (owner_id, resource_type, title, status, payload, created_at, updated_at) "
            "VALUES (NULL, 'course', 'Legacy shared course', 'active', '{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=OFF")
    legacy_engine.dispose()

    command.upgrade(config, "head")

    test_engine = create_engine(f"sqlite:///{database_path}")
    @event.listens_for(test_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    inspector = inspect(test_engine)
    for table in (
        "resources",
        "daily_activity_events",
        "conversations",
        "memories",
        "workflows",
        "daily_activity_consent",
        "daily_activity_consent_history",
    ):
        assert any(
            fk.get("constrained_columns") == ["owner_id"]
            and fk.get("referred_table") == "user_identities"
            and fk.get("referred_columns") == ["id"]
            for fk in inspector.get_foreign_keys(table)
        ), f"{table}.owner_id must reference user_identities.id"

    with test_engine.connect() as connection:
        owners = dict(connection.execute(text(
            "SELECT title, owner_id FROM resources WHERE title IN "
            "('Legacy private profile', 'Legacy shared course')"
        )).all())
    assert owners["Legacy private profile"] == "local"
    assert owners["Legacy shared course"] is None

    with Session(test_engine) as db:
        db.add(Resource(owner_id=None, resource_type="course", title="Shared catalogue", payload={}))
        db.commit()

    with Session(test_engine) as db:
        db.add(Resource(
            owner_id="identity-that-does-not-exist",
            resource_type="career_profile",
            title="Invalid owner",
            payload={},
        ))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

    test_engine.dispose()
