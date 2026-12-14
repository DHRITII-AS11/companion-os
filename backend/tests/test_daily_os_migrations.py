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


def _permit_legacy_ownerless_resource_rows(connection):
    """Model a pre-DB-05 database while exercising historical backfill migrations."""
    if connection.dialect.name == "sqlite":
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=ON")
    else:
        connection.exec_driver_sql(
            "ALTER TABLE resources DROP CONSTRAINT IF EXISTS ck_resources_null_owner_shared_type"
        )


def _restore_legacy_resource_checks(connection):
    if connection.dialect.name == "sqlite":
        connection.exec_driver_sql("PRAGMA ignore_check_constraints=OFF")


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
    assert {"daily_activity_events", "daily_activity_consent", "daily_activity_consent_history", "user_identities", "business_ledger_entries", "notifications", "security_audit_events", "rate_limit_buckets", "payment_refund_requests"} <= tables
    with engine.connect() as connection:
        if connection.dialect.name == "sqlite":
            identity_columns = {row[1] for row in connection.exec_driver_sql("PRAGMA table_info(user_identities)").all()}
        else:
            identity_columns = set(connection.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='user_identities'")).scalars())
    assert "token_version" in identity_columns
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_populated_legacy_database_backfills_events_once(migration_database):
    config, engine = migration_database
    command.upgrade(config, "0001_initial_schema")
    with engine.begin() as connection:
        _permit_legacy_ownerless_resource_rows(connection)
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
        _restore_legacy_resource_checks(connection)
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


def test_partial_normalized_store_still_backfills_every_legacy_row(migration_database):
    """A pre-existing normalized event must not starve legacy rows during adoption."""
    config, engine = migration_database
    command.upgrade(config, "0001_initial_schema")
    # Simulate an adopted normalized table from before principal ownership existed.
    id_type = "SERIAL" if engine.dialect.name == "postgresql" else "INTEGER"
    with engine.begin() as connection:
        _permit_legacy_ownerless_resource_rows(connection)
        connection.exec_driver_sql(
            "CREATE TABLE daily_activity_events ("
            f"id {id_type} PRIMARY KEY, source VARCHAR(48) NOT NULL, "
            "activity_type VARCHAR(48) NOT NULL, action VARCHAR(100) NOT NULL, "
            "outcome VARCHAR(32) NOT NULL, skill_tags JSON NOT NULL, "
            "duration_seconds INTEGER, score FLOAT, difficulty VARCHAR(24) NOT NULL DEFAULT 'unknown', "
            "evidence_ref VARCHAR(160), idempotency_key VARCHAR(160), "
            "occurred_at TIMESTAMP NOT NULL, recorded_at TIMESTAMP NOT NULL, "
            "schema_version INTEGER NOT NULL DEFAULT 1, "
            "CONSTRAINT uq_daily_activity_idempotency_key UNIQUE (idempotency_key))"
        )
        connection.execute(text(
            "INSERT INTO daily_activity_events "
            "(source, activity_type, action, outcome, skill_tags, difficulty, "
            "occurred_at, recorded_at, schema_version) "
            "VALUES ('quiz', 'quiz', 'already_normalized', 'passed', '[]', 'unknown', "
            "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)"
        ))
        connection.execute(text(
            "INSERT INTO resources (resource_type, title, status, payload, created_at, updated_at) "
            "VALUES (:kind, :title, :status, :payload, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ), {
            "kind": "activity_event",
            "title": "legacy event not yet copied",
            "status": "recorded",
            "payload": '{"source":"academy","activity_type":"lesson","action":"lesson_completed",'
                       '"outcome":"completed","skill_tags":["python"],'
                       '"occurred_at":"2026-01-01T12:00:00+00:00"}',
        })

        _restore_legacy_resource_checks(connection)
    command.upgrade(config, "head")
    with engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT action, idempotency_key FROM daily_activity_events ORDER BY id"
        )).all()
    assert [row.action for row in rows] == ["already_normalized", "lesson_completed"]
    assert rows[1].idempotency_key == "legacy-resource:1"


def test_identity_migration_seeds_only_the_legacy_local_principal(migration_database):
    config, engine = migration_database
    command.upgrade(config, "head")
    with engine.connect() as connection:
        users = connection.execute(text(
            "SELECT id, handle, display_name, is_active FROM user_identities"
        )).all()
    assert len(users) == 1
    assert tuple(users[0]) == ("local", "local", "Local Companion OS", True)



def test_user_ownership_migration_backfills_legacy_rows_to_local_and_adds_constraints(migration_database):
    config, engine = migration_database
    command.upgrade(config, "0004_user_identity_registry")
    with engine.begin() as connection:
        _permit_legacy_ownerless_resource_rows(connection)
        connection.execute(text(
            "INSERT INTO resources (resource_type, title, status, payload, created_at, updated_at) "
            "VALUES ('learner_profile', 'legacy profile', 'active', '{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO daily_activity_consent (id, analytics_enabled, retention_days, policy_version, updated_at) "
            "VALUES (1, TRUE, 90, 'legacy', CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO daily_activity_consent_history (analytics_enabled, retention_days, policy_version, changed_at) "
            "VALUES (TRUE, 90, 'legacy', CURRENT_TIMESTAMP)"
        ))
        connection.execute(text(
            "INSERT INTO daily_activity_events "
            "(source, activity_type, action, outcome, skill_tags, difficulty, idempotency_key, occurred_at, recorded_at, schema_version) "
            "VALUES ('quiz', 'quiz', 'legacy-owner', 'passed', '[]', 'unknown', 'legacy-key', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)"
        ))
        _restore_legacy_resource_checks(connection)
    command.upgrade(config, "head")
    with engine.connect() as connection:
        assert connection.execute(text(
            "SELECT owner_id FROM daily_activity_events WHERE action='legacy-owner'"
        )).scalar_one() == "local"
        assert connection.execute(text(
            "SELECT owner_id FROM daily_activity_consent WHERE id=1"
        )).scalar_one() == "local"
        assert connection.execute(text(
            "SELECT owner_id FROM daily_activity_consent_history"
        )).scalar_one() == "local"
        assert connection.execute(text(
            "SELECT owner_id FROM resources WHERE resource_type='learner_profile'"
        )).scalar_one() == "local"
        event_fks = connection.exec_driver_sql(
            "PRAGMA foreign_key_list('daily_activity_events')"
        ).all() if connection.dialect.name == "sqlite" else connection.execute(text(
            "SELECT constraint_name FROM information_schema.table_constraints "
            "WHERE table_name='daily_activity_events' AND constraint_type='FOREIGN KEY'"
        )).scalars().all()
        assert event_fks

def test_all_private_owner_tables_have_identity_foreign_keys_and_idempotency_constraints(migration_database):
    """The database, not only request middleware, must reject orphan tenant records."""
    config, engine = migration_database
    command.upgrade(config, "head")
    expected = {
        "resources", "conversations", "memories", "workflows",
        "daily_activity_events", "daily_activity_consent",
        "daily_activity_consent_history", "business_ledger_entries",
        "notifications", "security_audit_events", "payment_refund_requests",
    }
    with engine.connect() as connection:
        inspector = __import__("sqlalchemy").inspect(connection)
        for table in expected:
            owner_column = next(column for column in inspector.get_columns(table) if column["name"] == "owner_id")
            if table in {"conversations", "memories", "workflows"}:
                assert owner_column["nullable"] is False, f"{table}.owner_id must be NOT NULL"
            owner_fk = next((
                fk for fk in inspector.get_foreign_keys(table)
                if fk.get("constrained_columns") == ["owner_id"]
                and fk.get("referred_table") == "user_identities"
                and fk.get("referred_columns") == ["id"]
            ), None)
            assert owner_fk is not None, f"{table}.owner_id must reference user_identities.id"
            expected_delete = "SET NULL" if table == "security_audit_events" else "RESTRICT"
            assert (owner_fk.get("options") or {}).get("ondelete", "").upper() == expected_delete

        unique_constraints = {
            table: {
                tuple(constraint.get("column_names") or ())
                for constraint in inspector.get_unique_constraints(table)
            }
            for table in ("daily_activity_events", "business_ledger_entries", "notifications", "payment_refund_requests")
        }
        assert ("owner_id", "idempotency_key") in unique_constraints["daily_activity_events"]
        assert ("owner_id", "source", "external_ref") in unique_constraints["business_ledger_entries"]
        assert ("owner_id", "event_key") in unique_constraints["notifications"]
        assert ("owner_id", "idempotency_key") in unique_constraints["payment_refund_requests"]

def test_database_rejects_orphan_owner_rows_for_every_private_table(migration_database):
    from sqlalchemy.exc import IntegrityError

    config, engine = migration_database
    command.upgrade(config, "head")
    invalid_inserts = [
        "INSERT INTO conversations (owner_id, title, created_at, updated_at) VALUES (NULL, 'ownerless', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        "INSERT INTO memories (owner_id, category, content, importance, tags, created_at) VALUES (NULL, 'note', 'ownerless', 3, '[]', CURRENT_TIMESTAMP)",
        "INSERT INTO workflows (owner_id, title, objective, status, plan, result, created_at) VALUES (NULL, 'ownerless', 'test', 'queued', '[]', '{}', CURRENT_TIMESTAMP)",
        "INSERT INTO resources (owner_id, resource_type, title, status, payload, created_at, updated_at) VALUES ('missing-principal', 'private_note', 'orphan', 'active', '{}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        "INSERT INTO conversations (owner_id, title, created_at, updated_at) VALUES ('missing-principal', 'orphan', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        "INSERT INTO memories (owner_id, category, content, importance, tags, created_at) VALUES ('missing-principal', 'note', 'orphan', 3, '[]', CURRENT_TIMESTAMP)",
        "INSERT INTO workflows (owner_id, title, objective, status, plan, result, created_at) VALUES ('missing-principal', 'orphan', 'test', 'queued', '[]', '{}', CURRENT_TIMESTAMP)",
        "INSERT INTO daily_activity_events (owner_id, source, activity_type, action, outcome, skill_tags, difficulty, occurred_at, recorded_at, schema_version) VALUES ('missing-principal', 'test', 'test', 'orphan', 'failed', '[]', 'unknown', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)",
        "INSERT INTO daily_activity_consent (id, owner_id, analytics_enabled, retention_days, policy_version, updated_at) VALUES (91, 'missing-principal', FALSE, 90, 'test', CURRENT_TIMESTAMP)",
        "INSERT INTO daily_activity_consent_history (owner_id, analytics_enabled, retention_days, policy_version, changed_at) VALUES ('missing-principal', FALSE, 90, 'test', CURRENT_TIMESTAMP)",
        "INSERT INTO business_ledger_entries (owner_id, entry_type, amount_minor, currency, category, description, source, occurred_at, created_at) VALUES ('missing-principal', 'income', 100, 'INR', 'test', 'orphan', 'test', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        "INSERT INTO notifications (owner_id, event_key, category, title, message, status, scheduled_at, created_at, updated_at) VALUES ('missing-principal', 'orphan-event', 'reminder', 'orphan', 'orphan', 'scheduled', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
        "INSERT INTO security_audit_events (owner_id, request_id, method, route, status_code, client_fingerprint, created_at) VALUES ('missing-principal', 'orphan-request', 'GET', '/test', 200, 'fingerprint', CURRENT_TIMESTAMP)",
        "INSERT INTO payment_refund_requests (owner_id, payment_resource_id, payment_id, idempotency_key, amount_minor, status, created_at, updated_at) VALUES ('missing-principal', 1, 'pay_orphan', 'orphan-refund-request-0001', 100, 'requested', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
    ]
    with engine.connect() as connection:
        if connection.dialect.name == "sqlite":
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()
        for statement in invalid_inserts:
            with pytest.raises(IntegrityError):
                with connection.begin():
                    connection.execute(text(statement))

