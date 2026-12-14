"""Regression tests for tenant-session SQL/Core and raw-connection boundaries."""
import ast
from pathlib import Path

import pytest
from sqlalchemy import delete, select, text, update

from app.db import SessionLocal
from app.models import Resource, UserIdentity

BACKEND_ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = BACKEND_ROOT / "app"


def _seed_two_tenants():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="sql-alpha", handle="sql-alpha", display_name="SQL Alpha"),
            UserIdentity(id="sql-beta", handle="sql-beta", display_name="SQL Beta"),
            Resource(owner_id="sql-alpha", resource_type="private_note", title="alpha row", payload={}),
            Resource(owner_id="sql-beta", resource_type="private_note", title="beta row", payload={}),
        ])
        db.commit()


@pytest.mark.parametrize(
    "statement",
    [
        text("SELECT * FROM resources"),
        Resource.__table__.select(),
        select(Resource.__table__.c.id),
    ],
    ids=["textual-sql", "core-table-select", "core-column-select"],
)
def test_principal_session_rejects_text_and_core_reads(statement):
    _seed_two_tenants()
    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        with pytest.raises(PermissionError, match="Textual SQL and SQLAlchemy Core"):
            db.execute(statement)


@pytest.mark.parametrize(
    "statement",
    [
        update(Resource.__table__).where(Resource.__table__.c.owner_id == "sql-beta").values(title="pwned"),
        delete(Resource.__table__).where(Resource.__table__.c.owner_id == "sql-beta"),
    ],
    ids=["core-update", "core-delete"],
)
def test_principal_session_rejects_core_mutations(statement):
    _seed_two_tenants()
    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        with pytest.raises(PermissionError, match="Textual SQL and SQLAlchemy Core"):
            db.execute(statement)
        db.rollback()

    with SessionLocal() as db:
        assert db.scalar(select(Resource.id).where(Resource.title == "beta row")) is not None


def test_orm_queries_and_bulk_mutations_remain_tenant_scoped():
    _seed_two_tenants()
    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        rows = db.scalars(select(Resource).where(Resource.resource_type == "private_note")).all()
        assert [row.title for row in rows] == ["alpha row"]
        changed = db.execute(
            update(Resource)
            .where(Resource.resource_type == "private_note")
            .values(title="alpha updated")
        )
        assert changed.rowcount == 1
        db.commit()

    with SessionLocal() as db:
        titles = set(db.scalars(select(Resource.title).where(Resource.resource_type == "private_note")).all())
        assert titles == {"alpha updated", "beta row"}


def test_application_sql_escape_hatches_are_explicit_and_allowlisted():
    """Runtime app code must not add unreviewed SQL text or raw DB connections."""
    allowed_driver_sql = {"security_ops.py"}
    allowed_engine_connect = {"security_ops.py"}
    violations = []

    for path in APP_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Name) and func.id == "text":
                violations.append(f"{path.relative_to(APP_ROOT)}:{node.lineno}: sqlalchemy.text()")
            if isinstance(func, ast.Attribute) and func.attr == "exec_driver_sql":
                if path.name not in allowed_driver_sql:
                    violations.append(f"{path.relative_to(APP_ROOT)}:{node.lineno}: exec_driver_sql")
                elif not node.args or not isinstance(node.args[0], ast.Constant) or not isinstance(node.args[0].value, str):
                    violations.append(f"{path.relative_to(APP_ROOT)}:{node.lineno}: non-literal driver SQL")
            if isinstance(func, ast.Attribute) and func.attr == "connect":
                owner = func.value
                if isinstance(owner, ast.Name) and owner.id == "engine" and path.name not in allowed_engine_connect:
                    violations.append(f"{path.relative_to(APP_ROOT)}:{node.lineno}: engine.connect()")
            if isinstance(func, ast.Attribute) and func.attr == "connection":
                violations.append(f"{path.relative_to(APP_ROOT)}:{node.lineno}: direct Session.connection()")

    assert not violations, "Unreviewed database escape hatch(s): " + "; ".join(violations)
