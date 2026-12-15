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
        ])
        db.commit()
    with SessionLocal() as db:
        db.add_all([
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
    violations = []
    allowed_sql = {
        "SELECT 1",
        "SELECT version_num FROM alembic_version",
    }

    class Visitor(ast.NodeVisitor):
        def __init__(self, path, text_aliases, sqlalchemy_module_aliases):
            self.path = path
            self.text_aliases = text_aliases
            self.sqlalchemy_module_aliases = sqlalchemy_module_aliases
            self.function = None

        def visit_FunctionDef(self, node):
            previous = self.function
            self.function = node.name
            self.generic_visit(node)
            self.function = previous

        def visit_AsyncFunctionDef(self, node):
            previous = self.function
            self.function = node.name
            self.generic_visit(node)
            self.function = previous

        def visit_Call(self, node):
            func = node.func
            relative = str(self.path.relative_to(APP_ROOT))
            if isinstance(func, ast.Name) and func.id in self.text_aliases:
                violations.append(f"{relative}:{node.lineno}: sqlalchemy.text() via {func.id}")
            def root_name(value):
                while isinstance(value, ast.Attribute):
                    value = value.value
                return value.id if isinstance(value, ast.Name) else None

            if (
                isinstance(func, ast.Attribute)
                and func.attr == "text"
                and root_name(func.value) in self.sqlalchemy_module_aliases
            ):
                violations.append(f"{relative}:{node.lineno}: sqlalchemy module text()")
            if isinstance(func, ast.Attribute) and func.attr == "exec_driver_sql":
                if relative != "security_ops.py" or self.function != "readiness_status":
                    violations.append(f"{relative}:{node.lineno}: unapproved exec_driver_sql")
                elif not node.args or not isinstance(node.args[0], ast.Constant) or node.args[0].value not in allowed_sql:
                    violations.append(f"{relative}:{node.lineno}: non-allowlisted driver SQL")
            if isinstance(func, ast.Attribute) and func.attr == "connect":
                owner = func.value
                if isinstance(owner, ast.Name) and owner.id == "engine":
                    if relative != "security_ops.py" or self.function != "readiness_status":
                        violations.append(f"{relative}:{node.lineno}: unapproved engine.connect()")
            if isinstance(func, ast.Attribute) and func.attr in {"connection", "get_bind", "raw_connection"}:
                # This one call delegates to SQLAlchemy only after the tenant guard
                # above has rejected principal-scoped public connection access.
                guarded_session_delegate = (
                    relative == "db.py" and self.function == "connection"
                    and func.attr == "connection" and isinstance(func.value, ast.Call)
                    and isinstance(func.value.func, ast.Name) and func.value.func.id == "super"
                )
                guarded_engine_delegate = (
                    relative == "db.py" and self.function == "get_bind"
                    and func.attr == "get_bind" and isinstance(func.value, ast.Call)
                    and isinstance(func.value.func, ast.Name) and func.value.func.id == "super"
                )
                if not (guarded_session_delegate or guarded_engine_delegate):
                    violations.append(f"{relative}:{node.lineno}: direct connection escape hatch ({func.attr})")
            self.generic_visit(node)

    for path in APP_ROOT.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        text_aliases = {"text"}
        sqlalchemy_module_aliases = {"sqlalchemy"}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module in {
                "sqlalchemy", "sqlalchemy.sql", "sqlalchemy.sql.expression"
            }:
                text_aliases.update(
                    alias.asname or alias.name for alias in node.names if alias.name == "text"
                )
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "sqlalchemy" or alias.name.startswith("sqlalchemy."):
                        sqlalchemy_module_aliases.add(alias.asname or alias.name.split(".")[0])
        Visitor(path, text_aliases, sqlalchemy_module_aliases).visit(tree)

    assert not violations, "Unreviewed database escape hatch(s): " + "; ".join(violations)


def test_principal_session_rejects_public_connection_escape_hatch_but_orm_still_works():
    _seed_two_tenants()
    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        rows = db.scalars(select(Resource).where(Resource.resource_type == "private_note")).all()
        assert [row.title for row in rows] == ["alpha row"]
        with pytest.raises(PermissionError, match="Direct Connection access"):
            db.connection()


def test_principal_session_rejects_bulk_owner_and_refund_parent_reassignment():
    from app.models import PaymentRefundRequest

    _seed_two_tenants()
    with SessionLocal() as db:
        alpha_payment = Resource(owner_id="sql-alpha", resource_type="payment", title="alpha payment", payload={})
        beta_payment = Resource(owner_id="sql-beta", resource_type="payment", title="beta payment", payload={})
        db.add_all([alpha_payment, beta_payment])
        db.flush()
        refund = PaymentRefundRequest(
            owner_id="sql-alpha", payment_resource_id=alpha_payment.id,
            payment_id="provider-alpha", idempotency_key="alpha-refund",
            amount_minor=100, status="requested",
        )
        db.add(refund)
        db.commit()
        alpha_payment_id, beta_payment_id, refund_id = alpha_payment.id, beta_payment.id, refund.id

    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        with pytest.raises(PermissionError, match="Tenant ownership and parent references"):
            db.execute(
                update(Resource).where(Resource.id == alpha_payment_id).values(owner_id="sql-beta")
            )
        db.rollback()
        with pytest.raises(PermissionError, match="Tenant ownership and parent references"):
            db.execute(
                update(PaymentRefundRequest).where(PaymentRefundRequest.id == refund_id)
                .values(payment_resource_id=beta_payment_id)
            )
        db.rollback()


def test_principal_session_rejects_public_engine_extraction_but_orm_still_works():
    _seed_two_tenants()
    with SessionLocal() as db:
        db.info["principal_id"] = "sql-alpha"
        rows = db.scalars(select(Resource).where(Resource.resource_type == "private_note")).all()
        assert [row.title for row in rows] == ["alpha row"]
        with pytest.raises(PermissionError, match="Direct Engine access"):
            db.get_bind()
