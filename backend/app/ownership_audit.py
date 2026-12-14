"""Auditable exceptions for nullable principal ownership."""
from __future__ import annotations

from sqlalchemy import inspect, select, func
from sqlalchemy.engine import Connection

from app.db import Base, SHARED_RESOURCE_TYPES
from app import models  # noqa: F401 - register all mapped tables

NULLABLE_OWNER_EXCEPTIONS = {
    # Shared platform catalogues and curated knowledge are intentionally global.
    "resources": "owner_id may be NULL only for SHARED_RESOURCE_TYPES; enforced by a CHECK constraint.",
    # Preserve security metadata when an identity is deleted or a request is unauthenticated.
    "security_audit_events": "owner_id uses ON DELETE SET NULL; audit metadata is non-content and may be unattributed.",
}


def audit_nullable_ownership(connection: Connection) -> dict:
    """Return a machine-readable report and violations for every mapped owner_id."""
    inspector = inspect(connection)
    tables = set(inspector.get_table_names())
    violations: list[str] = []
    shared_rows: dict[str, int] = {}
    unattributed_audit_events = 0

    if "resources" not in tables:
        violations.append("resources table is missing")
    else:
        resource_table = Base.metadata.tables["resources"]
        rows = connection.execute(
            select(resource_table.c.resource_type, func.count())
            .where(resource_table.c.owner_id.is_(None))
            .group_by(resource_table.c.resource_type)
        ).all()
        for resource_type, count in rows:
            if resource_type not in SHARED_RESOURCE_TYPES:
                violations.append(
                    f"resources contains {count} ownerless row(s) of unapproved type {resource_type!r}"
                )
            else:
                shared_rows[resource_type] = int(count)

        check_names = {
            item.get("name")
            for item in inspector.get_check_constraints("resources")
        }
        if "ck_resources_null_owner_shared_type" not in check_names:
            violations.append("resources is missing ck_resources_null_owner_shared_type")

    for table in Base.metadata.tables.values():
        if table.name not in tables:
            continue
        owner_column = table.c.get("owner_id")
        if owner_column is None or not owner_column.nullable:
            continue
        if table.name not in NULLABLE_OWNER_EXCEPTIONS:
            violations.append(
                f"{table.name}.owner_id is nullable without a reviewed exception"
            )

    if "security_audit_events" in tables:
        audit_table = Base.metadata.tables["security_audit_events"]
        unattributed_audit_events = int(
            connection.execute(
                select(func.count())
                .select_from(audit_table)
                .where(audit_table.c.owner_id.is_(None))
            ).scalar_one()
        )
        owner_fk = next(
            (
                fk for fk in inspector.get_foreign_keys("security_audit_events")
                if fk.get("constrained_columns") == ["owner_id"]
                and fk.get("referred_table") == "user_identities"
            ),
            None,
        )
        if owner_fk is None or str(owner_fk.get("options", {}).get("ondelete", "")).upper() != "SET NULL":
            violations.append("security_audit_events.owner_id must retain audit rows with ON DELETE SET NULL")

    return {
        "status": "failed" if violations else "ok",
        "shared_ownerless_resources": shared_rows,
        "unattributed_security_audit_events": unattributed_audit_events,
        "nullable_owner_exceptions": NULLABLE_OWNER_EXCEPTIONS,
        "violations": violations,
    }
