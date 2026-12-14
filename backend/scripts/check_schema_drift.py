#!/usr/bin/env python3
"""Fail CI/deployment checks when the live DB is not at Alembic head or drifts."""
from __future__ import annotations

import sys
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))

from app.config import settings  # noqa: E402
from app.schema_drift import assert_schema_in_sync  # noqa: E402


def main() -> int:
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    script = ScriptDirectory.from_config(config)
    heads = script.get_heads()
    if len(heads) != 1:
        raise RuntimeError(f"Expected one Alembic migration head, found: {heads}")

    engine = create_engine(settings.database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            current = MigrationContext.configure(connection).get_current_revision()
            if current != heads[0]:
                raise RuntimeError(
                    f"Database is not at Alembic head: current={current!r}, expected={heads[0]!r}. "
                    "Run alembic upgrade head before schema-drift verification."
                )
            assert_schema_in_sync(connection)
    finally:
        engine.dispose()

    print(f"Schema verified: database is at Alembic head {heads[0]} with no ORM drift.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
