"""Guest-trial schema migration contract for fresh SQLite installs."""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.config import settings


def test_guest_trial_migrations_create_isolated_schema(tmp_path, monkeypatch):
    backend_root = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "fresh-guest-trial.db"
    monkeypatch.setattr(settings, "database_url", f"sqlite:///{database_path}")

    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "migrations"))
    command.upgrade(config, "head")

    engine = create_engine(f"sqlite:///{database_path}")
    try:
        inspector = inspect(engine)
        expected_tables = {
            "guest_trials",
            "guest_sessions",
            "guest_quotas",
            "guest_trial_records",
        }
        assert expected_tables.issubset(set(inspector.get_table_names()))

        expected_foreign_keys = {
            "guest_sessions": "guest_trials",
            "guest_quotas": "guest_trials",
            "guest_trial_records": "guest_trials",
        }
        for table, parent in expected_foreign_keys.items():
            foreign_keys = inspector.get_foreign_keys(table)
            assert any(
                fk.get("referred_table") == parent
                and fk.get("constrained_columns") == ["guest_id"]
                and fk.get("referred_columns") == ["id"]
                for fk in foreign_keys
            ), f"{table}.guest_id must reference {parent}.id"

        for table in expected_tables:
            columns = {column["name"] for column in inspector.get_columns(table)}
            assert "owner_id" not in columns, f"{table} must not reuse principal Resource ownership"

        session_columns = {column["name"] for column in inspector.get_columns("guest_sessions")}
        assert {"token_hash", "revoked_at", "expires_at"}.issubset(session_columns)
        constraints = inspector.get_check_constraints("guest_trial_records")
        assert any("record_type = 'trial_note'" in item.get("sqltext", "") for item in constraints)
    finally:
        engine.dispose()
