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
    """Reset the test schema while handling migration-only SQLite foreign keys.

    Alembic adds owner foreign keys that are intentionally absent from ORM metadata.
    SQLAlchemy therefore cannot order every DROP TABLE from metadata alone. Disable
    FK enforcement only for this isolated test-schema reset, then restore it before
    any test transaction runs.
    """
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        Base.metadata.drop_all(bind=connection)
        Base.metadata.create_all(bind=connection)
        connection.commit()
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")
        connection.commit()


@pytest.fixture(autouse=True)
def isolate_database_and_rate_limiter():
    """Give every integration test a clean schema and independent request budget."""
    _rate_limiter.reset()
    settings.api_token = ""
    settings.environment = "development"
    _reset_test_schema()
    # Integration tests explicitly opt in to behavioural event collection.
    with SessionLocal() as db:
        db.add(UserIdentity(id="local", handle="local", display_name="Local Companion OS"))
        db.add(ActivityConsent(id=1, owner_id="local", analytics_enabled=True, retention_days=365, policy_version='test'))
        db.commit()
    yield
    _rate_limiter.reset()
    _reset_test_schema()
