"""Fail closed when a new owner-bearing model is omitted from ORM tenant scoping."""
from app.db import Base
from app import models  # noqa: F401 — register every mapped model before inspection
from app.db import _scope_owned_resources


def test_every_owner_bearing_model_is_registered_in_principal_scope_policy():
    # Keep this list aligned with PrincipalScopedSession.get and
    # _scope_owned_resources in app/db.py. A new owner_id column must not silently
    # become globally readable just because its route has authentication.
    scoped_tables = {
        "resources",
        "conversations",
        "memories",
        "workflows",
        "daily_activity_events",
        "daily_activity_consent",
        "daily_activity_consent_history",
        "business_ledger_entries",
        "notifications",
        "security_audit_events",
    }
    owner_bearing_tables = {
        table.name for table in Base.metadata.tables.values()
        if "owner_id" in table.c
    }
    assert owner_bearing_tables == scoped_tables
