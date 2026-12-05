"""Keep API integration tests isolated from the user's local Companion OS database."""
import os
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///./companion_os_test.db"
os.environ["SCHEDULER_ENABLED"] = "false"

import pytest

@pytest.fixture(autouse=True)
def reset_process_rate_limiter():
    """Keep per-test HTTP request counts independent of the process-local throttle."""
    try:
        from app.main import _rate_limiter
        _rate_limiter.reset()
    except Exception:
        pass
    yield
    try:
        _rate_limiter.reset()
    except Exception:
        pass
