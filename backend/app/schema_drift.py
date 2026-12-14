"""Alembic/ORM schema drift detection for the active database."""
from __future__ import annotations

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection, inspect

from app.db import Base
from app import models  # noqa: F401 - register every mapped table

ALEMBIC_INTERNAL_TABLES = {"alembic_version"}


def find_schema_drift(connection: Connection) -> list[str]:
    """Return actionable drift descriptions; empty means schemas match."""
    migration_context = MigrationContext.configure(
        connection,
        opts={
            "target_metadata": Base.metadata,
            "compare_type": True,
            # Python-side defaults are not equivalent to server defaults.
            "compare_server_default": False,
        },
    )
    differences = compare_metadata(migration_context, Base.metadata)
    drift = [f"Alembic metadata difference: {difference!r}" for difference in differences]

    expected_tables = set(Base.metadata.tables)
    actual_tables = set(inspect(connection).get_table_names())
    unmanaged_tables = sorted(actual_tables - expected_tables - ALEMBIC_INTERNAL_TABLES)
    drift.extend(f"Unmanaged database table: {table}" for table in unmanaged_tables)
    return drift


def assert_schema_in_sync(connection: Connection) -> None:
    """Raise when the live schema and complete ORM metadata differ."""
    drift = find_schema_drift(connection)
    if drift:
        details = "\n".join(f" - {item}" for item in drift)
        raise RuntimeError(
            f"Database schema drift detected ({len(drift)} difference(s)):\n{details}"
        )
