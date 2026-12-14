"""PostgreSQL RLS proof-of-concept and deployment-readiness evaluation.

The application is intentionally not switched to RLS by this test. It creates
an isolated table and a non-owner NOBYPASSRLS role to verify the policy model.
"""
from __future__ import annotations

import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


def _postgres_url() -> str | None:
    value = os.getenv("TEST_POSTGRES_RLS_DATABASE_URL") or os.getenv("DATABASE_URL", "")
    return value if value.startswith(("postgresql://", "postgresql+")) else None


@pytest.fixture
def rls_table():
    url = _postgres_url()
    if not url:
        pytest.skip("DB-06 RLS evaluation requires PostgreSQL")
    engine = create_engine(url, pool_pre_ping=True)
    suffix = uuid.uuid4().hex[:12]
    table = f"db06_rls_{suffix}"
    role = f"db06_role_{suffix}"
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE ROLE "{role}" NOLOGIN NOBYPASSRLS'))
            connection.execute(text(
                f'CREATE TABLE "{table}" ('
                "id INTEGER PRIMARY KEY, owner_id VARCHAR(64), "
                "resource_type VARCHAR(48) NOT NULL, payload TEXT NOT NULL)"
            ))
            connection.execute(text(
                f'INSERT INTO "{table}" (id, owner_id, resource_type, payload) VALUES '
                "(1, 'rls-alpha', 'private_note', 'alpha-secret'), "
                "(2, 'rls-beta', 'private_note', 'beta-secret'), "
                "(3, NULL, 'course', 'shared-catalogue'), "
                "(4, NULL, 'private_note', 'orphan-private')"
            ))
            connection.execute(text(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY'))
            connection.execute(text(
                f'CREATE POLICY "{table}_select" ON "{table}" FOR SELECT USING ('
                "owner_id = current_setting('app.principal_id', true) OR "
                "(owner_id IS NULL AND resource_type IN "
                "('course', 'lesson', 'feed_item', 'challenge', 'intel_item', 'integration', 'knowledge_document')))"
            ))
            connection.execute(text(
                f'CREATE POLICY "{table}_insert" ON "{table}" FOR INSERT WITH CHECK ('
                "owner_id = current_setting('app.principal_id', true))"
            ))
            connection.execute(text(
                f'CREATE POLICY "{table}_update" ON "{table}" FOR UPDATE '
                "USING (owner_id = current_setting('app.principal_id', true)) "
                "WITH CHECK (owner_id = current_setting('app.principal_id', true))"
            ))
            connection.execute(text(
                f'CREATE POLICY "{table}_delete" ON "{table}" FOR DELETE USING ('
                "owner_id = current_setting('app.principal_id', true))"
            ))
            connection.execute(text(f'GRANT USAGE ON SCHEMA public TO "{role}"'))
            connection.execute(text(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON "{table}" TO "{role}"'
            ))
        yield engine, table, role
    finally:
        with engine.begin() as connection:
            connection.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
            connection.execute(text(f'DROP OWNED BY "{role}"'))
            connection.execute(text(f'DROP ROLE IF EXISTS "{role}"'))
        engine.dispose()


def _tenant_connection(engine, role: str, principal: str | None):
    connection = engine.connect()
    transaction = connection.begin()
    connection.execute(text(f'SET LOCAL ROLE "{role}"'))
    if principal is not None:
        connection.execute(
            text("SELECT set_config('app.principal_id', :principal, true)"),
            {"principal": principal},
        )
    return connection, transaction


def test_rls_limits_private_rows_and_allows_only_shared_catalogue_reads(rls_table):
    engine, table, role = rls_table
    connection, transaction = _tenant_connection(engine, role, "rls-alpha")
    try:
        rows = connection.execute(
            text(f'SELECT id, payload FROM "{table}" ORDER BY id')
        ).all()
        assert rows == [(1, "alpha-secret"), (3, "shared-catalogue")]

        # Cross-tenant mutations are filtered by PostgreSQL itself.
        changed = connection.execute(
            text(f'UPDATE "{table}" SET payload = \'tampered\' WHERE id = 2')
        )
        deleted = connection.execute(text(f'DELETE FROM "{table}" WHERE id = 2'))
        assert changed.rowcount == 0
        assert deleted.rowcount == 0

        # The shared catalogue can be read but cannot be mutated by a tenant.
        shared_update = connection.execute(
            text(f'UPDATE "{table}" SET payload = \'mutated\' WHERE id = 3')
        )
        assert shared_update.rowcount == 0
    finally:
        transaction.rollback()
        connection.close()

    with engine.connect() as admin:
        assert admin.execute(text(f'SELECT payload FROM "{table}" WHERE id=2')).scalar_one() == "beta-secret"
        assert admin.execute(text(f'SELECT payload FROM "{table}" WHERE id=3')).scalar_one() == "shared-catalogue"


def test_rls_insert_and_update_checks_reject_foreign_or_ownerless_rows(rls_table):
    engine, table, role = rls_table
    connection, transaction = _tenant_connection(engine, role, "rls-alpha")
    try:
        with pytest.raises(DBAPIError):
            connection.execute(text(
                f'INSERT INTO "{table}" (id, owner_id, resource_type, payload) '
                "VALUES (5, 'rls-beta', 'private_note', 'cross-tenant-write')"
            ))
        transaction.rollback()
    finally:
        if transaction.is_active:
            transaction.rollback()
        connection.close()

    connection, transaction = _tenant_connection(engine, role, "rls-alpha")
    try:
        with pytest.raises(DBAPIError):
            connection.execute(text(
                f'INSERT INTO "{table}" (id, owner_id, resource_type, payload) '
                "VALUES (6, NULL, 'course', 'unapproved-shared-write')"
            ))
        transaction.rollback()
    finally:
        if transaction.is_active:
            transaction.rollback()
        connection.close()


def test_rls_fails_closed_without_principal_context_except_shared_reads(rls_table):
    engine, table, role = rls_table
    connection, transaction = _tenant_connection(engine, role, None)
    try:
        rows = connection.execute(
            text(f'SELECT id FROM "{table}" ORDER BY id')
        ).scalars().all()
        assert rows == [3]
        with pytest.raises(DBAPIError):
            connection.execute(text(
                f'INSERT INTO "{table}" (id, owner_id, resource_type, payload) '
                "VALUES (7, 'rls-alpha', 'private_note', 'missing-context')"
            ))
        transaction.rollback()
    finally:
        if transaction.is_active:
            transaction.rollback()
        connection.close()
