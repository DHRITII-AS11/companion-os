"""Regression coverage for immutable shared Academy catalogue and tenant job recovery."""
import pytest
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Resource, UserIdentity
from app.academy_content import (CoursePatch, LessonCreate, LessonPatch, create_lesson, delete_course, delete_lesson, update_course, update_lesson)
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


def test_shared_lesson_is_not_mutable_or_deletable_by_a_learner():
    with SessionLocal() as db:
        db.add(UserIdentity(id="shared-lesson-user", handle="shared-lesson-user", display_name="Shared Lesson User"))
        course = Resource(owner_id=None, resource_type="course", title="Shared Course For Lesson", payload={})
        db.add(course)
        db.flush()
        lesson = Resource(owner_id=None, resource_type="lesson", title="Shared Lesson",
                          payload={"course_id": course.id, "order": 0, "version": 1})
        db.add(lesson)
        db.commit()
        course_id, lesson_id = course.id, lesson.id

    with SessionLocal() as db:
        db.info["principal_id"] = "shared-lesson-user"
        with pytest.raises(HTTPException) as update_error:
            update_lesson(course_id, lesson_id, LessonPatch(title="Tampered shared lesson"), db)
        assert update_error.value.status_code == 409
        with pytest.raises(HTTPException) as delete_error:
            delete_lesson(course_id, lesson_id, db)
        assert delete_error.value.status_code == 409
        assert db.get(Resource, lesson_id).title == "Shared Lesson"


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
            UserIdentity(id="render-gamma", handle="render-gamma", display_name="Render Gamma"),
        ])
        db.commit()
        db.add_all([
            Resource(owner_id="render-alpha", resource_type="media_job", title="Alpha render", status="running", payload={"project_id": 1, "started_at": (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()}),
            Resource(owner_id="render-beta", resource_type="media_job", title="Beta render", status="running", payload={"project_id": 2, "started_at": (datetime.now(timezone.utc) - timedelta(hours=7)).isoformat()}),
            Resource(owner_id="render-gamma", resource_type="media_job", title="Active render", status="running", payload={"project_id": 3, "started_at": datetime.now(timezone.utc).isoformat()}),
        ])
        db.commit()

    with SessionLocal() as db:
        db.info["principal_id"] = "render-alpha"
        assert recover_interrupted_render_jobs(db) == 1
        db.info["principal_id"] = "render-beta"
        assert recover_interrupted_render_jobs(db) == 1
        db.info["principal_id"] = "render-gamma"
        assert recover_interrupted_render_jobs(db) == 0

    with SessionLocal() as db:
        db.info["principal_id"] = "render-alpha"
        alpha = db.scalar(select(Resource).where(Resource.resource_type == "media_job"))
        assert alpha.status == "failed"
        db.info["principal_id"] = "render-beta"
        beta = db.scalar(select(Resource).where(Resource.resource_type == "media_job"))
        assert beta.status == "failed"
        db.info["principal_id"] = "render-gamma"
        active = db.scalar(select(Resource).where(Resource.resource_type == "media_job"))
        assert active.status == "running"
