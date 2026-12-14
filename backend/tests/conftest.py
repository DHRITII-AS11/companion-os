"""Keep API integration tests isolated from the user's local Companion OS database."""
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

# Set these before importing the application so its engine uses a dedicated test DB.
os.environ["DATABASE_URL"] = "sqlite:///./companion_os_test.db"
os.environ["SCHEDULER_ENABLED"] = "false"

import pytest
from app.db import Base, engine, SessionLocal
from app.models import ActivityConsent, UserIdentity
from app.config import settings
from app.main import _rate_limiter


def _reset_test_schema():
    """Reset the test schema without violating SQLite's FK pragma transaction rules.

    The migration chain adds foreign keys that are not represented in ORM metadata.
    SQLite ignores PRAGMA foreign_keys changes made inside a transaction, so set the
    pragma through the raw DBAPI connection before SQLAlchemy autobegins DDL work.
    Restore enforcement after the DDL transaction, even if schema creation fails.
    """
    with engine.connect() as connection:
        dbapi_connection = connection.connection.driver_connection
        dbapi_connection.execute("PRAGMA foreign_keys=OFF")
        try:
            Base.metadata.drop_all(bind=connection)
            # Alembic's version table is not part of ORM metadata. Remove it too,
            # otherwise the next app lifespan would believe migrations are applied
            # to the freshly recreated (but migration-free) tables.
            connection.exec_driver_sql("DROP TABLE IF EXISTS alembic_version")
            Base.metadata.create_all(bind=connection)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            dbapi_connection.execute("PRAGMA foreign_keys=ON")
        enabled = dbapi_connection.execute("PRAGMA foreign_keys").fetchone()[0]
        if enabled != 1:
            raise RuntimeError("SQLite foreign-key enforcement was not restored after test schema reset")


@pytest.fixture(autouse=True)
def isolate_database_and_rate_limiter():
    """Give every integration test a clean schema and independent request budget."""
    _rate_limiter.reset()
    settings.api_token = ""
    settings.environment = "development"
    _reset_test_schema()
    # Integration tests explicitly opt in to behavioural event collection.
    # Parent principal must exist before inserting rows protected by owner FKs.
    with SessionLocal() as db:
        db.add(UserIdentity(id="local", handle="local", display_name="Local Companion OS"))
        db.commit()
    with SessionLocal() as db:
        db.add(ActivityConsent(id=1, owner_id="local", analytics_enabled=True, retention_days=365, policy_version='test'))
        db.commit()
    yield
    _rate_limiter.reset()
    _reset_test_schema()
