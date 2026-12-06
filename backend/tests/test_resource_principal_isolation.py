"""Regression tests for request-scoped cross-principal Resource isolation."""
from sqlalchemy import select
from app.db import SessionLocal
from app.models import Resource, UserIdentity


def test_owned_resources_are_isolated_and_new_rows_get_owner():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="alpha", handle="alpha", display_name="Alpha"),
            UserIdentity(id="beta", handle="beta", display_name="Beta"),
            Resource(owner_id="alpha", resource_type="career_profile", title="Alpha profile", payload={}),
            Resource(owner_id="beta", resource_type="career_profile", title="Beta profile", payload={}),
            Resource(owner_id=None, resource_type="course", title="Shared course", payload={}),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "alpha"
        visible = db.scalars(select(Resource).where(Resource.resource_type == "career_profile")).all()
        assert [row.title for row in visible] == ["Alpha profile"]
        shared = db.scalars(select(Resource).where(Resource.resource_type == "course")).all()
        assert [row.title for row in shared] == ["Shared course"]
        created = Resource(resource_type="career_profile", title="New alpha profile", payload={})
        db.add(created)
        db.commit()
        assert created.owner_id == "alpha"

    with SessionLocal() as db:
        db.info["principal_id"] = "beta"
        visible = db.scalars(select(Resource).where(Resource.resource_type == "career_profile")).all()
        assert {row.title for row in visible} == {"Beta profile"}
        assert db.get(Resource, created.id) is None
