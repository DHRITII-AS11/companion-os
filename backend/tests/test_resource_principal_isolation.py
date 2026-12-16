"""Regression tests for request-scoped cross-principal Resource isolation."""
from datetime import datetime, timezone
from sqlalchemy import select
from app.db import SessionLocal
from app.models import (Resource, UserIdentity, ActivityEvent, ActivityConsent,
                         ActivityConsentHistory)


def test_owned_resources_are_isolated_and_new_rows_get_owner():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alpha", handle="alpha", display_name="Alpha"),
            UserIdentity(id="beta", handle="beta", display_name="Beta"),
            Resource(owner_id="alpha", resource_type="career_profile", title="Alpha profile", payload={}),
            Resource(owner_id="beta", resource_type="career_profile", title="Beta profile", payload={}),
            Resource(owner_id=None, resource_type="course", title="Shared course", payload={}),
            Resource(owner_id=None, resource_type="career_profile", title="Orphan private profile", payload={}),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        visible = db.scalars(select(Resource).where(Resource.resource_type == "career_profile")).all()
        assert [row.title for row in visible] == ["Alpha profile"]
        shared = db.scalars(select(Resource).where(Resource.resource_type == "course")).all()
        assert [row.title for row in shared] == ["Shared course"]
        # Unknown/private resource types with a missing owner must not leak.
        assert db.scalars(select(Resource).where(Resource.title == "Orphan private profile")).all() == []
        created = Resource(resource_type="career_profile", title="New alpha profile", payload={})
        db.add(created)
        db.commit()
        assert created.owner_id == "alpha"

    with SessionLocal() as db:
        db.info["principal_id"] = "beta"
        visible = db.scalars(select(Resource).where(Resource.resource_type == "career_profile")).all()
        assert {row.title for row in visible} == {"Beta profile"}
        assert db.get(Resource, created.id) is None



def test_session_get_cannot_reuse_another_principals_identity_map_entry():
    """A tenant switch must not let Session.get return a cached foreign row."""
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="cache-alpha", handle="cache-alpha", display_name="Alpha"),
            UserIdentity(id="cache-beta", handle="cache-beta", display_name="Beta"),
            Resource(owner_id="cache-alpha", resource_type="private_note", title="Alpha secret", payload={}),
            Resource(owner_id="cache-beta", resource_type="private_note", title="Beta secret", payload={}),
        ])
        db.commit()
        alpha_id = db.scalar(
            select(Resource.id).where(Resource.owner_id == "cache-alpha", Resource.title == "Alpha secret")
        )

    with SessionLocal() as db:
        db.info["principal_id"] = "cache-alpha"
        alpha_row = db.get(Resource, alpha_id)
        assert alpha_row is not None and alpha_row.title == "Alpha secret"

        # Simulate accidental principal reuse in an internal session. A plain
        # Session.get would otherwise return the identity-map object without SQL.
        db.info["principal_id"] = "cache-beta"
        assert db.get(Resource, alpha_id) is None

def test_daily_os_evidence_and_consent_are_isolated_by_principal():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="daily-alpha", handle="daily-alpha", display_name="Daily Alpha"),
            UserIdentity(id="daily-beta", handle="daily-beta", display_name="Daily Beta"),
        ])
        db.commit()
        db.add_all([
            ActivityEvent(owner_id="daily-alpha", source="academy", activity_type="lesson",
                          action="completed", outcome="success", skill_tags=["python"],
                          difficulty="beginner", occurred_at=datetime.now(timezone.utc)),
            ActivityEvent(owner_id="daily-beta", source="arena", activity_type="practice",
                          action="submitted", outcome="success", skill_tags=["c"],
                          difficulty="intermediate", occurred_at=datetime.now(timezone.utc)),
            ActivityConsent(owner_id="daily-alpha", analytics_enabled=True, retention_days=365),
            ActivityConsent(owner_id="daily-beta", analytics_enabled=False, retention_days=90),
            ActivityConsentHistory(owner_id="daily-alpha", analytics_enabled=True,
                                   retention_days=365, policy_version="1"),
            ActivityConsentHistory(owner_id="daily-beta", analytics_enabled=False,
                                   retention_days=90, policy_version="1"),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "daily-alpha"
        assert len(db.scalars(select(ActivityEvent)).all()) == 1
        assert db.scalar(select(ActivityConsent)).owner_id == "daily-alpha"
        assert len(db.scalars(select(ActivityConsentHistory)).all()) == 1

    with SessionLocal() as db:
        db.info["principal_id"] = "daily-beta"
        events = db.scalars(select(ActivityEvent)).all()
        assert len(events) == 1 and events[0].source == "arena"
        assert db.scalar(select(ActivityConsent)).owner_id == "daily-beta"
        assert len(db.scalars(select(ActivityConsentHistory)).all()) == 1



def test_shared_catalogue_resources_are_read_only_for_principals():
    with SessionLocal() as db:
        db.add(UserIdentity(id="catalog-user", handle="catalog-user", display_name="Catalog User"))
        shared = Resource(owner_id=None, resource_type="course", title="Immutable course", payload={})
        db.add(shared)
        db.commit()
        shared_id = shared.id

    with SessionLocal() as db:
        db.info["principal_id"] = "catalog-user"
        row = db.get(Resource, shared_id)
        row.title = "Tampered course"
        try:
            db.commit()
            assert False, "Expected shared catalogue mutation to be rejected"
        except PermissionError:
            db.rollback()

    with SessionLocal() as db:
        db.info["principal_id"] = "catalog-user"
        row = db.get(Resource, shared_id)
        db.delete(row)
        try:
            db.commit()
            assert False, "Expected shared catalogue deletion to be rejected"
        except PermissionError:
            db.rollback()


def test_bulk_mutations_cannot_change_or_delete_shared_catalogue():
    from sqlalchemy import update, delete
    with SessionLocal() as db:
        shared = Resource(owner_id=None, resource_type="course", title="Bulk immutable", payload={})
        db.add(shared)
        db.commit()
        shared_id = shared.id

    with SessionLocal() as db:
        db.info["principal_id"] = "catalog-user"
        db.execute(update(Resource).where(Resource.id == shared_id).values(title="Bulk tampered"))
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "catalog-user"
        row = db.get(Resource, shared_id)
        assert row is not None and row.title == "Bulk immutable"
        db.execute(delete(Resource).where(Resource.id == shared_id))
        db.commit()

    with SessionLocal() as db:
        assert db.get(Resource, shared_id) is not None


def test_personal_workspace_bootstrap_adopts_legacy_local_and_isolates_new_principals():
    from app.bootstrap import seed_personal_workspace

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="workspace-user", handle="workspace-user", display_name="Workspace User"),
            Resource(owner_id=None, resource_type="workspace", title="Legacy workspace", payload={}),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "local"
        local_workspace = seed_personal_workspace(db, "local")
        assert local_workspace.title == "Legacy workspace"
        assert local_workspace.owner_id == "local"

    with SessionLocal() as db:
        db.info["principal_id"] = "workspace-user"
        user_workspace = seed_personal_workspace(db, "workspace-user")
        assert user_workspace.owner_id == "workspace-user"
        assert user_workspace.id != local_workspace.id
        assert db.scalars(select(Resource).where(Resource.resource_type == "workspace")).all() == [user_workspace]


def test_sqlite_test_schema_reset_clears_alembic_state_and_restores_foreign_keys():
    from sqlalchemy import inspect
    from app.db import engine
    from conftest import _reset_test_schema

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS alembic_version "
            "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
        )
        connection.exec_driver_sql(
            "INSERT OR REPLACE INTO alembic_version (version_num) VALUES ('0010_owner_identity_foreign_keys')"
        )

    _reset_test_schema()

    with engine.connect() as connection:
        assert "alembic_version" not in inspect(connection).get_table_names()
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1


def test_bulk_core_updates_and_deletes_are_scoped_to_active_principal():
    """SQLAlchemy Core DML must receive the same tenant criteria as ORM reads."""
    from sqlalchemy import delete, update

    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="core-alpha", handle="core-alpha", display_name="Core Alpha"),
            UserIdentity(id="core-beta", handle="core-beta", display_name="Core Beta"),
        ])
        db.flush()
        alpha = Resource(owner_id="core-alpha", resource_type="private_note",
                         title="Alpha private", payload={"owner": "alpha"})
        beta = Resource(owner_id="core-beta", resource_type="private_note",
                        title="Beta private", payload={"owner": "beta"})
        db.add_all([alpha, beta])
        db.commit()
        beta_id = beta.id

    with SessionLocal() as db:
        db.info["principal_id"] = "core-alpha"
        changed = db.execute(
            update(Resource)
            .where(Resource.id == beta_id)
            .values(title="Cross-tenant tamper")
        )
        assert changed.rowcount == 0
        removed = db.execute(delete(Resource).where(Resource.id == beta_id))
        assert removed.rowcount == 0
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "core-beta"
        untouched = db.get(Resource, beta_id)
        assert untouched is not None
        assert untouched.title == "Beta private"
        assert untouched.payload == {"owner": "beta"}
