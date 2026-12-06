"""Persistent Academy course and lesson repository with explicit progress provenance."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.security import require_local_access
from app.daily_os_intelligence import emit_activity_event

router = APIRouter(prefix="/api/v1/academy/courses", tags=["Academy Course Repository"])


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def course_row(db: Session, course_id: int) -> Resource:
    row = db.get(Resource, course_id)
    if not row or row.resource_type != "course":
        raise HTTPException(404, "Academy course not found")
    return row

def require_personal_course(row: Resource) -> None:
    """Shared catalogue courses are immutable; learners can only edit their own courses."""
    if row.owner_id is None:
        raise HTTPException(409, "Shared catalogue courses are read-only. Create a personal course to modify course details.")


def require_personal_lesson(row: Resource) -> None:
    """Shared catalogue lessons are immutable; progress remains learner-owned."""
    if row.owner_id is None:
        raise HTTPException(409, "Shared catalogue lessons are read-only.")


def lesson_row(db: Session, course_id: int, lesson_id: int) -> Resource:
    row = db.get(Resource, lesson_id)
    if not row or row.resource_type != "lesson" or row.payload.get("course_id") != course_id:
        raise HTTPException(404, "Lesson not found in this course")
    return row


def lessons_for(db: Session, course_id: int) -> list[Resource]:
    rows = db.scalars(select(Resource).where(Resource.resource_type == "lesson").order_by(Resource.payload["order"].as_integer(), Resource.id)).all()
    return [row for row in rows if row.payload.get("course_id") == course_id]


def progress_for(db: Session, course_id: int) -> list[Resource]:
    rows = db.scalars(select(Resource).where(Resource.resource_type == "lesson_progress").order_by(Resource.updated_at.desc())).all()
    return [row for row in rows if row.payload.get("course_id") == course_id]


def lesson_view(row: Resource, progress: Resource | None = None) -> dict[str, Any]:
    return {"id": row.id, "title": row.title, "status": row.status, **row.payload,
            "progress": ({"status": progress.status, **progress.payload} if progress else None),
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None}


def course_view(db: Session, row: Resource, include_lessons: bool = False) -> dict[str, Any]:
    lessons = lessons_for(db, row.id)
    progress = progress_for(db, row.id)
    completed_ids = {item.payload.get("lesson_id") for item in progress if item.status == "completed" and item.payload.get("lesson_version") == next((l.payload.get("version", 1) for l in lessons if l.id == item.payload.get("lesson_id")), None)}
    result = {"id": row.id, "title": row.title, "status": row.status, **row.payload,
              "lesson_count": len(lessons), "completed_lessons": len(completed_ids),
              "progress_percent": round(len(completed_ids) / max(1, len(lessons)) * 100) if lessons else 0,
              "created_at": row.created_at.isoformat() if row.created_at else None,
              "updated_at": row.updated_at.isoformat() if row.updated_at else None}
    if include_lessons:
        by_lesson = {item.payload.get("lesson_id"): item for item in progress}
        result["lessons"] = [lesson_view(item, by_lesson.get(item.id)) for item in lessons]
    return result


class CourseCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=4000)
    level: str = Field(default="beginner-to-advanced", max_length=80)
    tags: list[str] = Field(default_factory=list, max_length=20)


class CoursePatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    level: str | None = Field(default=None, max_length=80)
    tags: list[str] | None = Field(default=None, max_length=20)


class LessonCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    objectives: list[str] = Field(min_length=1, max_length=12)
    prerequisites: list[str] = Field(default_factory=list, max_length=20)
    explanation: str = Field(min_length=30, max_length=16000)
    examples: list[dict[str, Any]] = Field(default_factory=list, max_length=12)
    practice_questions: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    hints: list[str] = Field(default_factory=list, max_length=20)
    references: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    difficulty: str = Field(default="beginner", pattern=r"^(beginner|intermediate|advanced)$")
    estimated_minutes: int = Field(default=20, ge=1, le=600)
    order: int | None = Field(default=None, ge=0, le=10000)


class LessonPatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    objectives: list[str] | None = Field(default=None, min_length=1, max_length=12)
    prerequisites: list[str] | None = Field(default=None, max_length=20)
    explanation: str | None = Field(default=None, min_length=30, max_length=16000)
    examples: list[dict[str, Any]] | None = Field(default=None, max_length=12)
    practice_questions: list[dict[str, Any]] | None = Field(default=None, max_length=20)
    hints: list[str] | None = Field(default=None, max_length=20)
    references: list[dict[str, Any]] | None = Field(default=None, max_length=20)
    difficulty: str | None = Field(default=None, pattern=r"^(beginner|intermediate|advanced)$")
    estimated_minutes: int | None = Field(default=None, ge=1, le=600)
    order: int | None = Field(default=None, ge=0, le=10000)


class LessonComplete(BaseModel):
    reflection: str = Field(min_length=30, max_length=4000)
    confidence: int = Field(default=3, ge=1, le=5)


class LessonReorder(BaseModel):
    lesson_ids: list[int] = Field(min_length=1, max_length=1000)


@router.get("")
def list_courses(db: Session = Depends(get_db), _=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "course").order_by(Resource.updated_at.desc())).all()
    return [course_view(db, row) for row in rows]


@router.post("")
def create_course(body: CourseCreate, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if len(body.title.strip()) < 3:
        raise HTTPException(422, "Course title must contain at least three non-whitespace characters")
    existing_courses = db.scalars(select(Resource).where(Resource.resource_type == "course")).all()
    if any(row.title.casefold() == body.title.strip().casefold() for row in existing_courses):
        raise HTTPException(409, "A course with this title already exists")
    stamp = now()
    row = Resource(resource_type="course", title=body.title.strip(), status="active",
                   payload={**body.model_dump(), "description": body.description.strip(), "tags": list(dict.fromkeys(body.tags)), "version": 1, "created_at": stamp, "updated_at": stamp})
    db.add(row); db.commit(); db.refresh(row)
    return course_view(db, row, True)


@router.get("/{course_id}")
def get_course(course_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    return course_view(db, course_row(db, course_id), True)


@router.patch("/{course_id}")
def update_course(course_id: int, body: CoursePatch, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = course_row(db, course_id)
    require_personal_course(row)
    data = {key: value for key, value in body.model_dump(exclude_unset=True).items() if value is not None}
    if "title" in data:
        title = data["title"].strip()
        if len(title) < 3: raise HTTPException(422, "Course title must contain at least three non-whitespace characters")
        duplicate = db.scalar(select(Resource).where(Resource.resource_type == "course", Resource.title == title, Resource.id != course_id))
        if duplicate: raise HTTPException(409, "A course with this title already exists")
        row.title = title
    if "tags" in data and data["tags"] is not None: data["tags"] = list(dict.fromkeys(data["tags"]))
    row.payload = {**row.payload, **{k: v for k, v in data.items() if k != "title"}, "version": int(row.payload.get("version", 1)) + 1, "updated_at": now()}
    db.commit(); db.refresh(row)
    return course_view(db, row, True)


@router.delete("/{course_id}")
def delete_course(course_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = course_row(db, course_id)
    require_personal_course(row)
    for item in lessons_for(db, course_id) + progress_for(db, course_id): db.delete(item)
    db.delete(row); db.commit()
    return {"deleted": True, "course_id": course_id}


@router.post("/{course_id}/lessons")
def create_lesson(course_id: int, body: LessonCreate, db: Session = Depends(get_db), _=Depends(require_local_access)):
    course = course_row(db, course_id); lessons = lessons_for(db, course_id)
    if len(body.title.strip()) < 3: raise HTTPException(422, "Lesson title must contain at least three non-whitespace characters")
    if any(not item.strip() for item in body.objectives): raise HTTPException(422, "Learning objectives cannot be blank")
    order = body.order if body.order is not None else (max((int(item.payload.get("order", 0)) for item in lessons), default=-1) + 1)
    if any(int(item.payload.get("order", -1)) == order for item in lessons): raise HTTPException(409, "Lesson order is already occupied")
    if any(item.title.casefold() == body.title.strip().casefold() for item in lessons): raise HTTPException(409, "A lesson with this title already exists in the course")
    stamp = now(); payload = {**body.model_dump(exclude={"title", "order"}), "course_id": course_id, "order": order, "version": 1, "generated_at": stamp, "created_at": stamp, "updated_at": stamp}
    row = Resource(resource_type="lesson", title=body.title.strip(), status="active", payload=payload)
    # Lessons are learner-owned even when attached to a shared catalogue course.
    # Do not mutate the ownerless shared course merely to update its timestamp.
    db.add(row)
    if course.owner_id is not None:
        course.payload = {**course.payload, "updated_at": stamp}
    db.commit(); db.refresh(row)
    return lesson_view(row)


@router.post("/{course_id}/lessons/reorder")
def reorder_lessons(course_id: int, body: LessonReorder, db: Session = Depends(get_db), _=Depends(require_local_access)):
    course = course_row(db, course_id)
    lessons = lessons_for(db, course_id)
    shared_lessons = [item for item in lessons if item.owner_id is None]
    personal_lessons = [item for item in lessons if item.owner_id is not None]
    reorderable = personal_lessons if shared_lessons else lessons
    current_ids = {item.id for item in reorderable}
    if len(body.lesson_ids) != len(set(body.lesson_ids)) or set(body.lesson_ids) != current_ids:
        if shared_lessons:
            raise HTTPException(409, "Shared catalogue lessons cannot be reordered; provide every personal lesson exactly once.")
        raise HTTPException(422, "lesson_ids must contain every course lesson exactly once")
    by_id = {item.id: item for item in reorderable}
    stamp = now()
    # Preserve the immutable shared sequence; personal additions follow it.
    start_order = max((int(item.payload.get("order", -1)) for item in shared_lessons), default=-1) + 1
    for offset, lesson_id in enumerate(body.lesson_ids):
        row = by_id[lesson_id]
        row.payload = {**row.payload, "order": start_order + offset, "updated_at": stamp}
    if course.owner_id is not None:
        course.payload = {**course.payload, "updated_at": stamp}
    db.commit()
    ordered = sorted(lessons_for(db, course_id), key=lambda item: (int(item.payload.get("order", 0)), item.id))
    return {"course_id": course_id, "lesson_ids": body.lesson_ids, "lessons": [lesson_view(item) for item in ordered]}


@router.get("/{course_id}/lessons/{lesson_id}")
def get_lesson(course_id: int, lesson_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = lesson_row(db, course_id, lesson_id)
    progress = db.scalar(select(Resource).where(Resource.resource_type == "lesson_progress", Resource.payload["lesson_id"].as_integer() == lesson_id).order_by(Resource.updated_at.desc()))
    return lesson_view(row, progress)


@router.patch("/{course_id}/lessons/{lesson_id}")
def update_lesson(course_id: int, lesson_id: int, body: LessonPatch, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = lesson_row(db, course_id, lesson_id)
    require_personal_lesson(row)
    data = {key: value for key, value in body.model_dump(exclude_unset=True).items() if value is not None}
    if "title" in data:
        title = data["title"].strip()
        if len(title) < 3: raise HTTPException(422, "Lesson title must contain at least three non-whitespace characters")
        if any(item.id != lesson_id and item.title.casefold() == title.casefold() for item in lessons_for(db, course_id)):
            raise HTTPException(409, "A lesson with this title already exists in the course")
        row.title = title
    if "objectives" in data and any(not item.strip() for item in data["objectives"]): raise HTTPException(422, "Learning objectives cannot be blank")
    if "order" in data and any(item.id != lesson_id and int(item.payload.get("order", -1)) == data["order"] for item in lessons_for(db, course_id)):
        raise HTTPException(409, "Lesson order is already occupied")
    content_fields = set(data) - {"title", "order"}
    changed_content = bool(content_fields)
    payload = {**row.payload, **{k: v for k, v in data.items() if k != "title"}, "updated_at": now()}
    if changed_content:
        payload["version"] = int(payload.get("version", 1)) + 1
        for progress in progress_for(db, course_id):
            if progress.payload.get("lesson_id") == lesson_id and progress.status == "completed":
                progress.status = "needs_refresh"
                progress.payload = {**progress.payload, "superseded_by_lesson_version": payload["version"], "updated_at": now()}
    row.payload = payload; db.commit(); db.refresh(row)
    return lesson_view(row)


@router.delete("/{course_id}/lessons/{lesson_id}")
def delete_lesson(course_id: int, lesson_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = lesson_row(db, course_id, lesson_id)
    require_personal_lesson(row)
    for progress in progress_for(db, course_id):
        if progress.payload.get("lesson_id") == lesson_id: db.delete(progress)
    db.delete(row); db.commit()
    return {"deleted": True, "lesson_id": lesson_id}


@router.post("/{course_id}/lessons/{lesson_id}/complete")
def complete_lesson(course_id: int, lesson_id: int, body: LessonComplete, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    lesson = lesson_row(db, course_id, lesson_id)
    if len(body.reflection.strip()) < 30: raise HTTPException(422, "Learning reflection must contain at least 30 non-whitespace characters")
    progress = db.scalar(select(Resource).where(Resource.resource_type == "lesson_progress", Resource.payload["lesson_id"].as_integer() == lesson_id).order_by(Resource.updated_at.desc()))
    already_completed = bool(progress and progress.status == "completed" and progress.payload.get("lesson_version") == lesson.payload.get("version", 1))
    stamp = now(); payload = {"course_id": course_id, "lesson_id": lesson_id, "lesson_version": lesson.payload.get("version", 1),
                              "reflection": body.reflection.strip(), "confidence": body.confidence,
                              "verification": "learner-reflection-self-report", "completed_at": stamp, "updated_at": stamp}
    if progress:
        progress.status = "completed"; progress.payload = payload
    else:
        progress = Resource(resource_type="lesson_progress", title=f"Completed: {lesson.title}", status="completed", payload=payload); db.add(progress)
    if not already_completed:
        tags = list(dict.fromkeys(
            str(tag).strip().casefold()
            for tag in [*lesson.payload.get("skill_tags", []), *lesson.payload.get("prerequisites", [])]
            if str(tag).strip()
        ))[:20]
        emit_activity_event(
            db, source="academy", activity_type="lesson", action="lesson_completed",
            outcome="completed", skill_tags=tags,
            duration_seconds=int(lesson.payload.get("estimated_minutes", 20)) * 60,
            difficulty=lesson.payload.get("difficulty", "unknown"),
            evidence_ref=f"academy:course:{course_id}:lesson:{lesson_id}:v{lesson.payload.get('version', 1)}",
            idempotency_key=f"academy:lesson:{course_id}:{lesson_id}:v{lesson.payload.get('version', 1)}:completed",
            owner_id=principal["user_id"],
        )
    db.commit(); db.refresh(progress)
    return {"lesson_id": lesson_id, "status": progress.status, "verification": payload["verification"], "completed_at": stamp,
            "course": course_view(db, course_row(db, course_id))}


@router.get("/{course_id}/progress")
def course_progress(course_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    course = course_row(db, course_id); lessons = lessons_for(db, course_id); progress = progress_for(db, course_id)
    current = {item.payload.get("lesson_id"): item for item in progress if item.status == "completed"}
    completed = [lesson for lesson in lessons if (current.get(lesson.id) and current[lesson.id].payload.get("lesson_version") == lesson.payload.get("version", 1))]
    return {"course_id": course.id, "total_lessons": len(lessons), "completed_lessons": len(completed),
            "progress_percent": round(len(completed) / max(1, len(lessons)) * 100) if lessons else 0,
            "completed": [{"lesson_id": lesson.id, "title": lesson.title, "verification": current[lesson.id].payload.get("verification"), "completed_at": current[lesson.id].payload.get("completed_at")} for lesson in completed],
            "remaining": [{"lesson_id": lesson.id, "title": lesson.title} for lesson in lessons if lesson not in completed]}
