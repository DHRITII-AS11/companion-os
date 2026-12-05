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
from app.db import Base, engine
from app.main import _rate_limiter


@pytest.fixture(autouse=True)
def isolate_database_and_rate_limiter():
    """Give every integration test a clean schema and independent request budget."""
    _rate_limiter.reset()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    _rate_limiter.reset()
    Base.metadata.drop_all(bind=engine)
