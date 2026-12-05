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


@pytest.fixture(autouse=True)
def isolate_database_and_rate_limiter():
    """Give every integration test a clean schema and independent request budget."""
    _rate_limiter.reset()
    settings.api_token = ""
    settings.environment = "development"
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    # Integration tests explicitly opt in to behavioural event collection.
    with SessionLocal() as db:
        db.add(UserIdentity(id="local", handle="local", display_name="Local Companion OS"))
        db.add(ActivityConsent(id=1, owner_id="local", analytics_enabled=True, retention_days=365, policy_version='test'))
        db.commit()
    yield
    _rate_limiter.reset()
    Base.metadata.drop_all(bind=engine)
