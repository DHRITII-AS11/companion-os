"""Regression tests for nullable principal ownership policy."""
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal, SHARED_RESOURCE_TYPES
from app.models import Resource, SecurityAuditEvent
from app.ownership_audit import audit_nullable_ownership


def test_ownerless_resources_are_limited_to_the_shared_allowlist():
    assert set(SHARED_RESOURCE_TYPES) == {
        "course", "lesson", "feed_item", "challenge",
        "intel_item", "integration", "knowledge_document",
    }
    with SessionLocal() as db:
        db.add(Resource(owner_id=None, resource_type="course", title="Shared course", payload={}))
        db.commit()

    with SessionLocal() as db:
        with pytest.raises(IntegrityError):
            db.add(Resource(
                owner_id=None,
                resource_type="career_profile",
                title="Private profile without owner",
                payload={},
            ))
            db.commit()
        db.rollback()


def test_nullable_ownership_audit_reports_only_reviewed_exceptions():
    with SessionLocal() as db:
        db.add_all([
            Resource(owner_id=None, resource_type="knowledge_document",
                     title="Curated platform knowledge", payload={"generated_by": "platform"}),
            SecurityAuditEvent(
                owner_id=None,
                request_id="nullable-owner-audit-health",
                method="GET",
                route="/health",
                status_code=200,
                client_fingerprint="0" * 64,
            ),
        ])
        db.commit()

    from app.db import engine
    with engine.connect() as connection:
        report = audit_nullable_ownership(connection)

    assert report["status"] == "ok", report["violations"]
    assert report["shared_ownerless_resources"]["knowledge_document"] == 1
    assert report["unattributed_security_audit_events"] >= 1
    assert "security_audit_events" in report["nullable_owner_exceptions"]


def test_personal_resource_creation_in_principal_session_never_remains_ownerless():
    with SessionLocal() as db:
        db.info["principal_id"] = "local"
        row = Resource(resource_type="career_profile", title="Local private profile", payload={})
        db.add(row)
        db.commit()
        assert row.owner_id == "local"
        assert db.scalar(
            select(Resource.id).where(Resource.id == row.id, Resource.owner_id == "local")
        ) == row.id
