"""Regression coverage for immutable shared Academy catalogue and tenant job recovery."""
import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Resource, UserIdentity
from app.academy_content import CoursePatch, LessonCreate, create_lesson, delete_course, update_course
from app.character_studio.service import recover_interrupted_render_jobs


def test_shared_course_is_not_mutable_or_deletable_by_a_learner():
    with SessionLocal() as db:
        db.add(UserIdentity(id="catalog-owner", handle="catalog-owner", display_name="Catalog Owner"))
        shared = Resource(owner_id=None, resource_type="course", title="Shared Academy Course", payload={"version": 1})
        db.add(shared)
        db.commit()
        shared_id = shared.id

    with SessionLocal() as db:
        db.info["principal_id"] = "catalog-owner"
        with pytest.raises(HTTPException) as update_error:
            update_course(shared_id, CoursePatch(description="Attempted shared edit"), db)
        assert update_error.value.status_code == 409
        with pytest.raises(HTTPException) as delete_error:
            delete_course(shared_id, db)
        assert delete_error.value.status_code == 409
        assert db.get(Resource, shared_id).title == "Shared Academy Course"


def test_learner_can_add_private_lesson_to_shared_course_without_mutating_catalogue():
    with SessionLocal() as db:
        db.add(UserIdentity(id="lesson-owner", handle="lesson-owner", display_name="Lesson Owner"))
        shared = Resource(owner_id=None, resource_type="course", title="Shared Learning Path", payload={"version": 1})
        db.add(shared)
        db.commit()
        shared_id = shared.id
        original_payload = dict(shared.payload)

    with SessionLocal() as db:
        db.info["principal_id"] = "lesson-owner"
        lesson = create_lesson(
            shared_id,
            LessonCreate(title="My Private Lesson", objectives=["Understand isolation"],
                         explanation="A sufficiently detailed explanation for the learner-owned lesson."),
            db,
        )
        assert lesson["title"] == "My Private Lesson"
        assert db.get(Resource, lesson["id"]).owner_id == "lesson-owner"
        shared_after = db.get(Resource, shared_id)
        assert shared_after.owner_id is None
        assert shared_after.payload == original_payload


def test_interrupted_render_recovery_is_scoped_and_can_recover_each_principal():
    with SessionLocal() as db:
        db.add_all([
            UserIdentity(id="render-alpha", handle="render-alpha", display_name="Render Alpha"),
            UserIdentity(id="render-beta", handle="render-beta", display_name="Render Beta"),
        ])
        db.commit()
        db.add_all([
            Resource(owner_id="render-alpha", resource_type="media_job", title="Alpha render", status="running", payload={"project_id": 1}),
            Resource(owner_id="render-beta", resource_type="media_job", title="Beta render", status="running", payload={"project_id": 2}),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "render-alpha"
        assert recover_interrupted_render_jobs(db) == 1
        db.info["principal_id"] = "render-beta"
        assert recover_interrupted_render_jobs(db) == 1

    with SessionLocal() as db:
        db.info["principal_id"] = "render-alpha"
        alpha = db.scalar(select(Resource).where(Resource.resource_type == "media_job"))
        assert alpha.status == "failed"
        db.info["principal_id"] = "render-beta"
        beta = db.scalar(select(Resource).where(Resource.resource_type == "media_job"))
        assert beta.status == "failed"
