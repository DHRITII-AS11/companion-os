"""Regression coverage for the authoritative Alembic chain and owner constraints."""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal, engine
from app.models import Resource


def test_alembic_upgrade_adds_owner_identity_foreign_keys():
    backend_root = Path(__file__).resolve().parents[1]
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "migrations"))
    command.upgrade(config, "head")

    inspector = inspect(engine)
    for table in (
        "resources",
        "conversations",
        "memories",
        "workflows",
        "daily_activity_consent",
        "daily_activity_consent_history",
    ):
        assert any(
            fk.get("constrained_columns") == ["owner_id"]
            and fk.get("referred_table") == "user_identities"
            and fk.get("referred_columns") == ["id"]
            for fk in inspector.get_foreign_keys(table)
        ), f"{table}.owner_id must reference user_identities.id"


def test_sqlite_rejects_unknown_resource_owner_and_allows_shared_catalogue():
    with SessionLocal() as db:
        db.add(Resource(owner_id=None, resource_type="course", title="Shared catalogue", payload={}))
        db.commit()

    with SessionLocal() as db:
        db.add(Resource(
            owner_id="identity-that-does-not-exist",
            resource_type="career_profile",
            title="Invalid owner",
            payload={},
        ))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
