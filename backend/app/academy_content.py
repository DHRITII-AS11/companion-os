"""Persistent Academy course and lesson repository with explicit progress provenance."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.catalog import STARTER_COURSES
from app.security import require_local_access
from app.daily_os_intelligence import emit_activity_event
from app.teaching_strategy import fallback_teaching_plan, teaching_contract_prompt, vocabulary_cards, audit_vocabulary_coverage, enrich_vocabulary_cards
from app.academy_curriculum import course_blueprint
from app.academy_practice import build_practice_sheet, score_mcqs, validate_practice_sheet, adaptive_remediation
from app.academy_graph import prerequisite_status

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
    chapter_groups: dict[tuple[int, str], list[Resource]] = {}
    for lesson in lessons:
        chapter_order = int(lesson.payload.get("chapter_order", 0) or 0)
        chapter_title = str(lesson.payload.get("chapter_title") or "Course lessons")
        chapter_groups.setdefault((chapter_order, chapter_title), []).append(lesson)
    chapters = [
        {"id": f"{order}:{title}", "title": title, "order": order,
         "lesson_count": len(items), "lesson_ids": [item.id for item in items]}
        for (order, title), items in sorted(chapter_groups.items(), key=lambda entry: entry[0][0])
    ]
    result = {"id": row.id, "title": row.title, "status": row.status, **row.payload,
              "lesson_count": len(lessons), "chapter_count": len(chapters), "chapters": chapters,
              "completed_lessons": len(completed_ids),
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

class LessonAssessmentSubmission(BaseModel):
    mcq_answers: dict[str, str] = Field(default_factory=dict)
    written_answers: dict[str, str] = Field(default_factory=dict)
    homework_submissions: dict[str, str] = Field(default_factory=dict)
    learner_reflection: str = Field(default="", max_length=4000)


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


@router.get("/{course_id}/lessons/{lesson_id}/practice-sheet")
def get_lesson_practice_sheet(course_id: int, lesson_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    course = course_row(db, course_id)
    lesson = lesson_row(db, course_id, lesson_id)
    sheet = build_practice_sheet(lesson.payload, course.title)
    quality = validate_practice_sheet(sheet)
    if not quality["valid"]:
        raise HTTPException(500, "Generated practice sheet failed question-quality validation.")
    sheet["quality"] = quality
    # Never send answer keys or rationales before submission; scoring uses the
    # server-side generator output independently.
    for question in sheet.get("mcqs", []):
        question.pop("correct_option", None)
        question.pop("explanation", None)
        question.pop("option_rationales", None)
    return sheet


@router.post("/{course_id}/lessons/{lesson_id}/assessments")
def submit_lesson_assessment(course_id: int, lesson_id: int, body: LessonAssessmentSubmission,
                             db: Session = Depends(get_db), principal=Depends(require_local_access)):
    course = course_row(db, course_id)
    lesson = lesson_row(db, course_id, lesson_id)
    sheet = build_practice_sheet(lesson.payload, course.title)
    required_mcqs = {item["id"] for item in sheet["mcqs"]}
    if set(body.mcq_answers) != required_mcqs:
        raise HTTPException(422, "Answer every multiple-choice question before submitting the assessment.")
    allowed_options = {item["id"]: {option["id"] for option in question["options"]}
                       for question in sheet["mcqs"] for item in [question]}
    for question_id, answer in body.mcq_answers.items():
        if answer not in allowed_options.get(question_id, set()):
            raise HTTPException(422, f"Invalid option for {question_id}.")
    allowed_written = {item["id"] for item in sheet["written_questions"]}
    allowed_homework = {item["id"] for item in sheet["homework"]}
    if set(body.written_answers) - allowed_written or set(body.homework_submissions) - allowed_homework:
        raise HTTPException(422, "Submission contains an unknown written question or homework task.")
    if any(len(value.strip()) < 20 for value in body.written_answers.values()):
        raise HTTPException(422, "Each written answer must contain at least 20 non-whitespace characters.")
    if any(len(value.strip()) < 30 for value in body.homework_submissions.values()):
        raise HTTPException(422, "Each homework submission must contain at least 30 non-whitespace characters.")
    quality = validate_practice_sheet(sheet)
    if not quality["valid"]:
        raise HTTPException(500, "Generated practice sheet failed question-quality validation.")
    scored = score_mcqs(sheet, body.mcq_answers)
    adaptive_plan = adaptive_remediation(sheet, scored)
    previous_rows = db.scalars(select(Resource).where(
        Resource.resource_type == "academy_assessment_submission",
        Resource.owner_id == principal["user_id"],
    ).order_by(Resource.created_at.desc())).all()
    previous_score = next((row.payload.get("mcq", {}).get("percentage") for row in previous_rows
                           if row.payload.get("course_id") == course_id and row.payload.get("lesson_id") == lesson_id
                           and isinstance(row.payload.get("mcq"), dict)
                           and isinstance(row.payload.get("mcq", {}).get("percentage"), (int, float))), None)
    from app.academy_intelligence import compare_assessment_performance, performance_coach
    performance = compare_assessment_performance(scored["percentage"], previous_score)
    coaching = performance_coach(performance, adaptive_plan.get("weak_concepts", []))
    stamp = now()
    principal_id = principal["user_id"]
    submission = Resource(
        resource_type="academy_assessment_submission",
        title=f"Assessment: {lesson.title}",
        status="pending_review" if body.written_answers or body.homework_submissions else "auto_scored",
        owner_id=principal_id,
        payload={
            "course_id": course_id, "lesson_id": lesson_id,
            "performance_comparison": performance, "coach_feedback": coaching,
            "adaptive_plan": adaptive_plan, "question_quality": quality,
            "lesson_version": lesson.payload.get("version", 1),
            "sheet_version": sheet["version"], "mcq": scored,
            "written_answers": body.written_answers,
            "homework_submissions": body.homework_submissions,
            "learner_reflection": body.learner_reflection.strip(),
            "review_status": "pending" if body.written_answers or body.homework_submissions else "not_required",
            "submitted_at": stamp, "updated_at": stamp,
        },
    )
    db.add(submission)
    emit_activity_event(
        db, source="academy", activity_type="assessment", action="lesson_assessment_submitted",
        outcome="submitted", skill_tags=list(dict.fromkeys([str(x).casefold() for x in lesson.payload.get("skill_tags", [])]))[:20],
        duration_seconds=None, difficulty=lesson.payload.get("difficulty", "unknown"),
        evidence_ref=f"academy:assessment:{course_id}:{lesson_id}:{lesson.payload.get('version', 1)}",
        idempotency_key=None, owner_id=principal_id,
    )
    db.commit()
    db.refresh(submission)
    return {"submission_id": submission.id, "status": submission.status, "mcq_score": scored,
            "review_status": submission.payload["review_status"], "submitted_at": stamp,
            "performance_comparison": performance, "coach_feedback": coaching,
            "adaptive_plan": adaptive_plan, "question_quality": quality,
            "message": "🎉 Your practice sheet is submitted. Written work is awaiting review." if submission.status == "pending_review" else "🎉 Your MCQ practice sheet is submitted and auto-scored."}


@router.get("/{course_id}/lessons/{lesson_id}/assessments")
def list_lesson_assessments(course_id: int, lesson_id: int, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    lesson_row(db, course_id, lesson_id)
    rows = db.scalars(select(Resource).where(
        Resource.resource_type == "academy_assessment_submission",
        Resource.owner_id == principal["user_id"],
    ).order_by(Resource.created_at.desc())).all()
    return [{"id": row.id, "status": row.status, "mcq": row.payload.get("mcq"),
             "review_status": row.payload.get("review_status"), "submitted_at": row.payload.get("submitted_at")}
            for row in rows if row.payload.get("course_id") == course_id and row.payload.get("lesson_id") == lesson_id]


@router.get("/{course_id}/curriculum/readiness")
def curriculum_readiness(course_id: int, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Return evidence-backed prerequisite readiness without blocking free exploration."""
    course = course_row(db, course_id)
    graph = (course.payload or {}).get("curriculum", {}).get("concept_graph", {})
    concepts = graph.get("concepts", [])
    dependencies = graph.get("dependencies", [])
    if not graph or not graph.get("validation", {}).get("valid"):
        raise HTTPException(409, "This course does not have a validated prerequisite graph.")
    lesson_by_concept = {item.payload.get("concept_id"): item for item in lessons_for(db, course_id)
                         if item.payload.get("concept_id")}
    rows = db.scalars(select(Resource).where(
        Resource.owner_id == principal["user_id"],
        Resource.resource_type.in_(("academy_assessment_submission", "academy_homework_evidence")),
    ).order_by(Resource.created_at.desc())).all()
    evidence_by_lesson: dict[int, dict[str, Any]] = {}
    for row in rows:
        payload = row.payload or {}
        if payload.get("course_id") != course_id:
            continue
        lesson_id = payload.get("lesson_id")
        item = evidence_by_lesson.setdefault(lesson_id, {"mcq_pass": False, "reviewed_meets": False, "evidence_types": set()})
        if row.resource_type == "academy_assessment_submission":
            mcq = payload.get("mcq") or {}
            if isinstance(mcq.get("percentage"), (int, float)) and mcq["percentage"] >= 80:
                item["mcq_pass"] = True
                item["evidence_types"].add("mcq")
            review = payload.get("review") or {}
            if review.get("judgement") == "meets":
                item["reviewed_meets"] = True
                if payload.get("written_answers"): item["evidence_types"].add("reviewed_written")
                if payload.get("homework_submissions"): item["evidence_types"].add("reviewed_text_homework")
        else:
            review = payload.get("review") or {}
            if review.get("judgement") == "meets":
                item["reviewed_meets"] = True
                item["evidence_types"].add("reviewed_file_artifact")
    demonstrated = set()
    evidence_by_concept = {}
    for concept_id, lesson in lesson_by_concept.items():
        evidence = evidence_by_lesson.get(lesson.id, {})
        # A quiz alone is insufficient: require a reviewed non-MCQ artifact too.
        passed = bool(evidence.get("mcq_pass") and evidence.get("reviewed_meets")
                      and any(value.startswith("reviewed_") for value in evidence.get("evidence_types", set())))
        if passed:
            demonstrated.add(concept_id)
        evidence_by_concept[concept_id] = {
            "lesson_id": lesson.id, "demonstrated": passed,
            "evidence_types": sorted(evidence.get("evidence_types", set())),
            "rule": "MCQ >= 80% plus instructor-reviewed artifact judged meets; conservative progression signal, not mastery.",
        }
    nodes = []
    for concept in concepts:
        concept_id = concept["id"]
        if concept.get("kind") == "external_entry_requirement":
            nodes.append({**concept, "status": "diagnostic_required", "demonstrated": False,
                          "ready_for_study": True, "ready_for_independent_assessment": False,
                          "message": "This entry requirement is not yet assessed inside this course. Review it or complete a diagnostic."})
            continue
        readiness = prerequisite_status(concept_id, dependencies, demonstrated)
        evidence = evidence_by_concept.get(concept_id, {})
        missing_internal = [item for item in readiness["missing"]
                            if next((node.get("kind") for node in concepts if node["id"] == item), None) != "external_entry_requirement"]
        missing_external = [item for item in readiness["missing"] if item not in missing_internal]
        nodes.append({**concept, "status": "demonstrated" if evidence.get("demonstrated") else "in_progress",
                      "demonstrated": bool(evidence.get("demonstrated")), "ready_for_study": True,
                      "ready_for_independent_assessment": not missing_internal,
                      "missing_prerequisites": missing_internal,
                      "unassessed_entry_requirements": missing_external,
                      "evidence": evidence})
    return {"course_id": course_id, "graph_valid": True,
            "topological_order": graph.get("topological_order", []), "nodes": nodes,
            "demonstrated_concept_ids": sorted(demonstrated),
            "policy": "Free exploration is always allowed. Prerequisites guide recommended order; a concept is considered demonstrated only after an 80% MCQ result and a reviewed non-MCQ artifact judged meets. This is not a mastery or certification claim."}


@router.get("/{course_id}/progress")
def course_progress(course_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    course = course_row(db, course_id); lessons = lessons_for(db, course_id); progress = progress_for(db, course_id)
    current = {item.payload.get("lesson_id"): item for item in progress if item.status == "completed"}
    completed = [lesson for lesson in lessons if (current.get(lesson.id) and current[lesson.id].payload.get("lesson_version") == lesson.payload.get("version", 1))]
    return {"course_id": course.id, "total_lessons": len(lessons), "completed_lessons": len(completed),
            "progress_percent": round(len(completed) / max(1, len(lessons)) * 100) if lessons else 0,
            "completed": [{"lesson_id": lesson.id, "title": lesson.title, "verification": current[lesson.id].payload.get("verification"), "completed_at": current[lesson.id].payload.get("completed_at")} for lesson in completed],
            "remaining": [{"lesson_id": lesson.id, "title": lesson.title} for lesson in lessons if lesson not in completed]}


class CourseGenerateRequest(BaseModel):
    goal: str = Field(min_length=8, max_length=1000)
    learner_level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    lesson_count: int = Field(default=6, ge=4, le=12)
    source_document_id: int | None = None
    target_outcome: str = Field(default="", max_length=500)


def _course_fallback_lessons(goal: str, level: str, count: int) -> list[dict[str, Any]]:
    """Honest concept-sensitive teaching scaffold when no model provider is configured."""
    topics = [
        ("Foundations and mental models", "Motivate the concept from the problem it solves."),
        ("Core concepts and mechanisms", "Unpack definitions, assumptions and causal mechanisms."),
        ("Worked examples and traces", "Show every meaningful intermediate step."),
        ("Misconceptions and boundaries", "Contrast correct reasoning with plausible near-misses."),
        ("Applications and trade-offs", "Choose the concept under realistic constraints."),
        ("Transfer practice and capstone", "Apply the concept in a changed context and combine related ideas."),
        ("Debugging and deeper reasoning", "Diagnose failures by tracing the mechanism."),
        ("Performance and reliability", "Evaluate the limits and operating conditions."),
        ("Advanced extensions", "Explore variants only after the core mechanism is clear."),
        ("Independent synthesis", "Connect the concepts into one coherent mental model."),
        ("Applied engineering", "Use the ideas in a practical deliverable."),
        ("Review and retention", "Retrieve, explain and apply the ideas after a delay."),
    ]
    selected = topics[:count]
    result = []
    for index, (title, purpose) in enumerate(selected):
        plan = fallback_teaching_plan(goal, title, level)
        import re
        concept_id = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-") or f"concept-{index+1}"
        result.append({
            "title": title,
            "concept_id": concept_id,
            "vocabulary": vocabulary_cards(goal, title),
            "objectives": [f"Explain the role of {title.lower()} in {goal}.",
                           f"Trace or derive the core mechanism using an example from {goal}.",
                           "Apply the idea to a changed situation and explain its limits."],
            "prerequisites": [selected[index - 1][0]] if index else [],
            "explanation": (f"{purpose} Learning goal: {goal}. {plan['mental_model']} {plan['precise_explanation']} "
                            + " ".join(plan["step_by_step"])),
            "examples": [plan["worked_example"], {"title": "Transfer example",
                         "scenario": f"Change one important condition in a {goal} problem.",
                         "approach": plan["transfer_example"]}],
            "practice_questions": [
                {"question": f"What problem does {title.lower()} solve in {goal}?", "difficulty": level},
                {"question": "Trace the mechanism and explain the purpose of each step.", "difficulty": level},
                {"question": "Change one assumption: what changes, and why?", "difficulty": "advanced" if level == "advanced" else "intermediate"}],
            "hints": ["Start from the problem the concept is designed to solve.",
                      "Make intermediate states visible; do not jump to the final result.",
                      "Compare a near-miss and explain exactly where its reasoning breaks."],
            "difficulty": level, "estimated_minutes": 35 if index < 3 else 50,
            "engineering_scenario": f"Apply {title.lower()} to a realistic situation related to {goal}; state assumptions and constraints before choosing an approach.",
            "solution_approach": plan["teaching_method"],
            "stage_content": {
                "understand": {"prompt": "Motivate the idea, define its vocabulary and establish a mental model.", "why": plan["mental_model"]},
                "visualize": {"prompt": "Draw a concept map, state trace, derivation or component flow appropriate to this topic.", "why": "Choose a representation that makes the hidden mechanism observable."},
                "explore": {"prompt": "Compare a normal example with a near-miss or counterexample.", "why": plan["common_misconceptions"][0]},
                "investigate": {"prompt": "Change one assumption and predict the effect before checking it.", "why": "This reveals boundary conditions and prevents rote memorization."},
                "solve": {"prompt": "Work through a new problem, showing every intermediate decision.", "why": plan["concept_check"]},
                "practice": {"prompt": "Solve a transfer problem with different inputs or constraints.", "why": "A changed context checks whether the mental model transfers."},
                "demonstrate": {"prompt": "Explain the concept, its assumptions, one use case and one limitation.", "why": "A concise explanation exposes gaps in the learner's mental model."}},
            **plan,
        })
    return result

def _clean_generated_lessons(raw_lessons: Any, goal: str, level: str, count: int) -> list[dict[str, Any]] | None:
    if not isinstance(raw_lessons, list) or len(raw_lessons) < 4:
        return None
    cleaned = []
    stage_names = ("understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate")
    for index, raw in enumerate(raw_lessons[:count]):
        if not isinstance(raw, dict):
            return None
        title = str(raw.get("title", "")).strip()[:180]
        explanation = str(raw.get("explanation", "")).strip()[:16000]
        objectives = [str(x).strip()[:300] for x in raw.get("objectives", []) if str(x).strip()][:12] if isinstance(raw.get("objectives"), list) else []
        step_by_step = [str(x).strip() for x in raw.get("step_by_step", []) if str(x).strip()] if isinstance(raw.get("step_by_step"), list) else []
        misconceptions = [str(x).strip() for x in raw.get("common_misconceptions", []) if str(x).strip()] if isinstance(raw.get("common_misconceptions"), list) else []
        worked_example = raw.get("worked_example")
        required_teaching = (
            len(str(raw.get("mental_model", "")).strip()) >= 40
            and len(str(raw.get("precise_explanation", "")).strip()) >= 60
            and len(step_by_step) >= 3
            and isinstance(worked_example, (dict, str))
            and bool(worked_example)
            and bool(misconceptions)
            and len(str(raw.get("when_to_use", "")).strip()) >= 20
            and len(str(raw.get("tradeoffs", "")).strip()) >= 20
            and len(str(raw.get("transfer_example", "")).strip()) >= 20
            and len(str(raw.get("concept_check", "")).strip()) >= 15
            and len(str(raw.get("recap", "")).strip()) >= 20
        )
        if len(title) < 3 or len(explanation) < 100 or not objectives or not required_teaching:
            return None
        stage_content = raw.get("stage_content") if isinstance(raw.get("stage_content"), dict) else {}
        cleaned_stages = {}
        for stage in stage_names:
            item = stage_content.get(stage, {})
            if not isinstance(item, dict):
                item = {}
            cleaned_stages[stage] = {
                "prompt": str(item.get("prompt") or f"{stage.title()} the concept and connect it to the learning goal.")[:600],
                "why": str(item.get("why") or f"Apply this stage to {goal}.")[:800],
            }
        import re
        concept_id = re.sub(r"[^a-z0-9]+", "-", title.casefold()).strip("-") or f"concept-{index+1}"
        cleaned.append({
            "title": title,
            "concept_id": concept_id,
            "objectives": objectives,
            "prerequisites": [str(x).strip()[:180] for x in raw.get("prerequisites", []) if str(x).strip()][:20] if isinstance(raw.get("prerequisites"), list) else [],
            "explanation": explanation,
            "examples": [x for x in raw.get("examples", []) if isinstance(x, dict)][:8] if isinstance(raw.get("examples"), list) else [],
            "practice_questions": [x for x in raw.get("practice_questions", []) if isinstance(x, dict)][:12] if isinstance(raw.get("practice_questions"), list) else [],
            "hints": [str(x).strip()[:500] for x in raw.get("hints", []) if str(x).strip()][:12] if isinstance(raw.get("hints"), list) else [],
            "references": [],
            "difficulty": str(raw.get("difficulty", level)) if str(raw.get("difficulty", level)) in {"beginner", "intermediate", "advanced"} else level,
            "estimated_minutes": max(5, min(240, int(raw.get("estimated_minutes", 35) or 35))),
            "engineering_scenario": str(raw.get("engineering_scenario", ""))[:3000],
            "solution_approach": str(raw.get("solution_approach", ""))[:3000],
            "stage_content": cleaned_stages,
            "vocabulary": [
                {"term": str(item.get("term", "")).strip()[:100],
                 "plain_language": str(item.get("plain_language", "")).strip()[:600],
                 "technical_definition": str(item.get("technical_definition", "")).strip()[:1000],
                 "why_it_matters": str(item.get("why_it_matters", "")).strip()[:500],
                 "prerequisite_terms": [str(term).strip()[:100] for term in item.get("prerequisite_terms", []) if str(term).strip()][:8]}
                for item in raw.get("vocabulary", [])
                if isinstance(item, dict) and str(item.get("term", "")).strip()
                and str(item.get("plain_language", "")).strip()
                and str(item.get("technical_definition", "")).strip()
            ][:30] if isinstance(raw.get("vocabulary"), list) else [],
            "vocabulary_notice": "Each unfamiliar term should be defined before it is used; missing glossary entries must be flagged for authoring review.",
            "teaching_method": str(raw.get("teaching_method", "")).strip()[:1200],
            "teaching_domain": str(raw.get("teaching_domain", "")).strip()[:80],
            "mental_model": str(raw.get("mental_model", "")).strip()[:2400],
            "precise_explanation": str(raw.get("precise_explanation", "")).strip()[:5000],
            "step_by_step": [x[:1200] for x in step_by_step[:16]],
            "worked_example": worked_example if isinstance(worked_example, (dict, str)) else {},
            "common_misconceptions": [x[:1200] for x in misconceptions[:12]],
            "when_to_use": str(raw.get("when_to_use", "")).strip()[:1600],
            "tradeoffs": str(raw.get("tradeoffs", "")).strip()[:1600],
            "transfer_example": str(raw.get("transfer_example", "")).strip()[:1600],
            "concept_check": str(raw.get("concept_check", "")).strip()[:1200],
            "recap": str(raw.get("recap", "")).strip()[:1200],
            "human_intro": str(raw.get("human_intro", "")).strip()[:1000],
            "visual_cue": str(raw.get("visual_cue", "")).strip()[:500],
            "visual_alt_text": str(raw.get("visual_alt_text", "")).strip()[:300],
            "presentation_style": "warm-conversational-technical",
        })
    return cleaned if len(cleaned) >= 4 else None


@router.post("/generate")
def generate_course(body: CourseGenerateRequest, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    """Generate a learner-owned, goal-driven course; model output is schema-checked with a deterministic fallback."""
    goal = body.goal.strip()
    if len(goal) < 8:
        raise HTTPException(422, "Learning goal must contain at least eight non-whitespace characters")
    source = None
    source_context = ""
    source_chunks: list[dict[str, Any]] = []
    source_refs: list[dict[str, Any]] = []
    if body.source_document_id is not None:
        source = db.get(Resource, body.source_document_id)
        if not source or source.resource_type != "knowledge_document":
            raise HTTPException(404, "Source document not found in your Knowledge Library")
        all_chunks = [chunk for chunk in source.payload.get("chunks", []) if isinstance(chunk, dict)]
        # Retrieve source passages relevant to the learner's goal instead of blindly taking
        # the first pages of a long document. Keep a deterministic first-chunk fallback.
        try:
            from app.knowledge_library import _rank
            source_chunks = _rank(goal, all_chunks, limit=8)
        except Exception:
            source_chunks = []
        if not source_chunks:
            source_chunks = all_chunks[:8]
        source_context = "\n\n".join(
            f"[{source.title} · page {chunk.get('page', 1)} · {chunk.get('id', 'chunk')}]\n{str(chunk.get('text', ''))[:1400]}"
            for chunk in source_chunks
        )[:10000]
        source_refs = [
            {"label": f"{source.title} · page {chunk.get('page', 1)} · {chunk.get('id', 'chunk')}",
             "document_id": source.id, "chunk_id": chunk.get("id"), "page": chunk.get("page", 1)}
            for chunk in source_chunks[:5]
        ]

    lessons = None
    generation_mode = "deterministic-scaffold"
    generated_title = ""
    generated_description = ""
    generated_tags = []
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            prompt = (
                "Design a rigorous, learner-centred course. Return JSON only with title, description, tags and lessons. "
                "Write like an excellent human instructor: warm, conversational, encouraging and clear, while preserving technical precision. "
                "Use short paragraphs, concrete analogies, explain jargon on first use, and speak directly to the learner. For every technical term a beginner may not know, return a vocabulary array with term, plain_language, technical_definition, why_it_matters and prerequisite_terms; define prerequisite terms before relying on them. Never invent definitions for terms outside supplied source knowledge. "
                "Use a small number of meaningful emojis as visual signposts, never as decoration in every sentence. "
                "Suggest a GIF or short animation only when it genuinely clarifies a process; return a concise visual cue and alt text, not an unverified external URL. "
                "Every lesson must connect to a realistic product, production incident, startup constraint or mature engineering team's problem. "
                "Include a practice sheet with scenario-based twisted MCQs, written transfer questions, homework and a practical assignment. "
                "Each lesson must contain title, objectives, prerequisites, explanation, examples, practice_questions, "
                "hints, difficulty, estimated_minutes, engineering_scenario, solution_approach, stage_content, teaching_method, "
                "teaching_domain, mental_model, precise_explanation, step_by_step, worked_example, common_misconceptions, "
                "when_to_use, tradeoffs, transfer_example, concept_check and recap. Do not reuse one generic explanation template. "
                "Match the method to the concept: trace algorithms and invariants; derive mathematics; sequence system events; "
                "model relational data and transactions; walk AI/ML representations, objectives and evaluation; reason from "
                "security assets and trust boundaries; trace web actions through browser, API and persistence. "
                "Explain why the idea exists, its mental model, precise definition, stepwise mechanism, fully worked example, "
                "near-miss misconception, usage boundaries, trade-offs, transfer task, retrieval check with rationale and recap. "
                "Show intermediate reasoning; avoid vague filler. Adapt to learner level. Ground source-specific claims in excerpts. "
                "Never invent URLs, citations, outputs, experiments or completed projects. Teaching and understanding take priority; "
                "this is not a certification workflow. Return 4 to the requested lesson count."
                + teaching_contract_prompt(goal, body.learner_level)
            )
            request = {
                "learning_goal": goal, "target_outcome": body.target_outcome,
                "learner_level": body.learner_level, "lesson_count": body.lesson_count,
                "source_excerpts": source_context,
            }
            generated = complete_json(prompt, str(request), max_tokens=6000)
            lessons = _clean_generated_lessons(generated.get("lessons"), goal, body.learner_level, body.lesson_count)
            if lessons:
                for generated_lesson in lessons:
                    authored = generated_lesson.get("vocabulary", [])
                    curated = vocabulary_cards(goal, generated_lesson.get("title", ""))
                    seen_terms = {str(item.get("term", "")).casefold() for item in authored if isinstance(item, dict)}
                    generated_lesson["vocabulary"] = enrich_vocabulary_cards((authored + [item for item in curated if item["term"].casefold() not in seen_terms])[:30])
                    generated_lesson["vocabulary_audit"] = audit_vocabulary_coverage(generated_lesson)
                generated_title = str(generated.get("title", "")).strip()[:180]
                generated_description = str(generated.get("description", "")).strip()[:4000]
                generated_tags = [str(x).strip()[:50] for x in generated.get("tags", []) if str(x).strip()][:20] if isinstance(generated.get("tags"), list) else []
                generation_mode = "configured-model-structured-generation"
    except Exception:
        # A provider outage or malformed response must not create a partial course.
        lessons = None

    if lessons is None:
        lessons = _course_fallback_lessons(goal, body.learner_level, body.lesson_count)
        for fallback_lesson in lessons:
            fallback_lesson["vocabulary_audit"] = audit_vocabulary_coverage(fallback_lesson)
        if source is not None:
            for index, item in enumerate(lessons):
                if not source_chunks:
                    break
                chunk = source_chunks[index % len(source_chunks)]
                excerpt = str(chunk.get("text", ""))[:1200]
                item["source_excerpt"] = excerpt
                item["explanation"] += "\n\nSource material to study and verify:\n" + excerpt
    curriculum = course_blueprint(goal, [item["title"] for item in lessons])
    graph_concepts = [item for item in curriculum["concept_graph"]["concepts"] if item.get("kind") == "course_concept"]
    for index, item in enumerate(lessons):
        item["concept_id"] = graph_concepts[index]["id"]
        item["prerequisites"] = list(dict.fromkeys([*(item.get("prerequisites") or []), *curriculum["prerequisites"]]))
        item["engineering_lab"] = {**curriculum["labs"][index], **(item.get("engineering_lab") or {})}
        item["project_ladder"] = curriculum["project_ladder"]
        item["capability_outcome"] = f"Demonstrate: {item['title']}"
        item["assessment_evidence"] = ["independent solution", "edge-case explanation", "reviewed practical artifact"]
        item["curriculum_version"] = curriculum["curriculum_version"]
    title = generated_title or f"{goal[:145]} — Learning Path"
    description = generated_description or (
        f"A {body.learner_level}-level, practical course generated from the learning goal. "
        f"Target outcome: {body.target_outcome.strip() or 'understand, apply, test and demonstrate the skill'}. "
        "Each lesson includes a seven-stage learning guide, engineering scenario, solution approach and independent practice."
    )
    stamp = now()
    course = Resource(
        resource_type="course", title=title, status="active",
        payload={
            "description": description, "level": body.learner_level,
            "tags": list(dict.fromkeys([*generated_tags, "ai-generated", "capability-based"])),
            "version": 1, "generated_by": "academy-course-generator",
            "generation_mode": generation_mode, "learning_goal": goal,
            "target_outcome": body.target_outcome.strip() or curriculum["target_outcome"],
            "curriculum": curriculum,
            "prerequisites": curriculum["prerequisites"],
            "progression_model": curriculum["progression_model"],
            "curriculum_version": curriculum["curriculum_version"],
            "source_document_id": source.id if source else None,
            "source_references": source_refs, "lesson_count": len(lessons),
            "progress_model": "lesson-progress-is-not-mastery",
            "created_at": stamp, "updated_at": stamp,
        },
    )
    db.add(course)
    db.flush()
    lesson_rows = []
    for index, item in enumerate(lessons):
        references = [
            {"label": ref["label"], "url": f"companion://knowledge/{ref['document_id']}/{ref['chunk_id']}",
             "document_id": ref["document_id"], "chunk_id": ref["chunk_id"], "page": ref["page"]}
            for ref in source_refs[:3]
        ]
        chapter_order = min(2, (index * 3) // max(1, len(lessons)))
        chapter_title = ("Foundations" if chapter_order == 0 else
                         "Applied Engineering" if chapter_order == 1 else
                         "Capstone & Production")
        payload = {
            **item, "course_id": course.id, "order": index, "version": 1,
            "chapter_order": chapter_order, "chapter_title": chapter_title,
            "skill_tags": [goal[:80]], "references": references,
            "generated_at": stamp, "created_at": stamp, "updated_at": stamp,
        }
        lesson = Resource(resource_type="lesson", title=item["title"], status="active", payload=payload)
        db.add(lesson)
        db.flush()
        lesson_rows.append(lesson)

    # A generated course also becomes an unlockable skill path, so goal-based learning
    # joins the same prerequisite, stage, evidence and mastery system as curated paths.
    path = Resource(
        resource_type="learning_path", title=f"{title[:145]} · Skill Path", status="active",
        payload={
            "description": f"Capability progression generated from the goal: {goal}",
            "course_id": course.id, "learning_goal": goal,
            "source_document_id": source.id if source else None,
            "node_ids": [], "generated_by": "academy-course-generator",
            "created_at": stamp, "updated_at": stamp,
        },
    )
    db.add(path)
    db.flush()
    node_ids = []
    for index, (item, lesson) in enumerate(zip(lessons, lesson_rows)):
        stages = {stage: False for stage in ("understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate")}
        node = Resource(
            resource_type="skill", title=item["title"],
            status="available" if index == 0 else "locked",
            payload={
                "path_id": path.id, "course_id": course.id, "lesson_id": lesson.id,
                "order": index, "level": item.get("difficulty", body.learner_level),
                "objective": " ".join(item.get("objectives", [])),
                "project": item.get("engineering_scenario") or f"Demonstrate {item['title']} in a working project.",
                "domain": "goal-generated-course",
                "prerequisite_indexes": [] if index == 0 else [index - 1],
                "unlocked": index == 0, "stages": stages,
                "stage_content": item.get("stage_content", {}),
                "assessment_problem_id": None,
                "assessment": {"type": "course-lesson-evidence", "lesson_id": lesson.id},
                "evidence": [], "xp": 0,
                "source_document_id": source.id if source else None,
                "created_at": stamp, "updated_at": stamp,
            },
        )
        db.add(node)
        db.flush()
        node_ids.append(node.id)
    path.payload = {**path.payload, "node_ids": node_ids, "updated_at": now()}
    course.payload = {**course.payload, "learning_path_id": path.id, "updated_at": now()}
    db.commit()
    db.refresh(course)
    return {**course_view(db, course, True), "generation_mode": generation_mode,
            "learning_path": {"id": path.id, "title": path.title, "node_ids": node_ids},
            "source_document": {"id": source.id, "title": source.title} if source else None,
            "notice": "Generated course and skill path are learning drafts. Verify technical details and complete practical work before treating any capability as demonstrated."}


def _curated_lesson(course_title: str, module_title: str, order: int) -> dict[str, Any]:
    level = "beginner" if order == 0 else "intermediate" if order < 2 else "advanced"
    plan = fallback_teaching_plan(f"{course_title}: {module_title}", module_title, level)
    stage_copy = {
        "understand": ("Explain the purpose, vocabulary and core mental model.", "A strong mental model prevents cargo-cult implementation."),
        "visualize": ("Draw the flow, data structure or system boundary.", "A visual trace makes hidden state and dependencies inspectable."),
        "explore": ("Compare practical use cases and alternative approaches.", "Engineering choices depend on constraints and context."),
        "investigate": ("Analyse a realistic failure or incomplete implementation.", "Diagnosis starts with evidence, not guesses."),
        "solve": ("Plan a solution and justify the design decisions.", "A reasoned approach is easier to test and maintain."),
        "practice": ("Complete independent exercises and test boundary cases.", "Repeated retrieval and application strengthen usable knowledge."),
        "demonstrate": ("Build and explain a working artifact.", "A reviewed artifact provides stronger evidence than lesson completion."),
    }
    lesson = {
        "title": module_title,
        "vocabulary": vocabulary_cards(course_title, module_title),
        "human_intro": f"👋 Let's make {module_title} feel practical. We'll start with the problem it solves, unpack the mechanism, then use it in a realistic {course_title.lower()} task.",
        "visual_cue": f"Create a short annotated animation showing the key state changes in {module_title}.",
        "visual_alt_text": f"Animated step-by-step explanation of {module_title}.",
        "presentation_style": "warm-conversational-technical",
        "objectives": [
            f"Explain the central ideas in {module_title}.",
            f"Apply {module_title} in a practical {course_title.lower()} scenario.",
            "Compare at least two approaches and justify a choice using explicit constraints.",
        ],
        "prerequisites": [],
        "explanation": (
            f"This module introduces {module_title} as part of {course_title}. "
            f"{plan['mental_model']} {plan['precise_explanation']} "
            + " ".join(plan["step_by_step"])
            + " Connect the mechanism to a realistic task, identify assumptions and failure modes, and compare relevant alternatives."
        ),
        "teaching_method": plan["teaching_method"],
        "teaching_domain": plan["teaching_domain"],
        "mental_model": plan["mental_model"],
        "precise_explanation": plan["precise_explanation"],
        "step_by_step": plan["step_by_step"],
        "worked_example": plan["worked_example"],
        "common_misconceptions": plan["common_misconceptions"],
        "when_to_use": plan["when_to_use"],
        "tradeoffs": plan["tradeoffs"],
        "transfer_example": plan["transfer_example"],
        "concept_check": plan["concept_check"],
        "recap": plan["recap"],
        "examples": [{
            "title": "Practical engineering walkthrough",
            "scenario": f"A team must use {module_title} in a deliverable from {course_title}.",
            "approach": "Clarify requirements, model the flow, implement a small vertical slice, test edge cases and document trade-offs.",
        }],
        "practice_questions": [
            {"question": f"What problem does {module_title} solve, and what assumptions does the standard approach make?", "difficulty": "beginner"},
            {"question": f"Describe a real failure mode related to {module_title} and how you would investigate it.", "difficulty": "intermediate"},
            {"question": "Compare two possible implementations and justify one using measurable constraints.", "difficulty": "advanced"},
        ],
        "hints": [
            "State the requirement and expected behaviour before choosing a solution.",
            "Trace a concrete example by hand and identify the invariant.",
            "Test one boundary case and one failure case before polishing the implementation.",
        ],
        "references": [],
        "difficulty": "beginner" if order == 0 else "intermediate" if order < 2 else "advanced",
        "estimated_minutes": 45,
        "engineering_scenario": f"Deliver a small, testable feature that uses {module_title}. Include requirements, implementation, tests and a concise design note.",
        "solution_approach": "Requirements → model → compare approaches → implement → test edge cases → review → document.",
        "stage_content": {
            **{key: {"prompt": value[0], "why": value[1]} for key, value in stage_copy.items()},
            "understand": {"prompt": plan["mental_model"], "why": "The mental model explains the problem and mechanism before terminology becomes abstract."},
            "visualize": {"prompt": f"Create a representation suited to {plan['teaching_domain']}: {', '.join(plan['worked_example'].get('approach', [])) if isinstance(plan['worked_example'], dict) else 'a worked example'}.", "why": "The representation should expose the hidden state, data flow or derivation."},
            "explore": {"prompt": plan["common_misconceptions"][0], "why": "A near-miss reveals the boundary between correct and incorrect reasoning."},
            "investigate": {"prompt": plan["tradeoffs"], "why": "Trade-offs make assumptions and operating conditions explicit."},
            "solve": {"prompt": plan["step_by_step"][0], "why": plan["concept_check"]},
            "practice": {"prompt": plan["transfer_example"], "why": "A changed context checks transfer rather than memorization."},
            "demonstrate": {"prompt": plan["recap"], "why": "A concise explanation exposes gaps in the learner's mental model."},
        },
    }
    lesson["vocabulary_audit"] = audit_vocabulary_coverage(lesson)
    return lesson



@router.post("/catalog/seed")
def seed_curated_course_catalog(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Idempotently materialize platform-owned starter courses for the trusted operator."""
    # Shared catalogue writes are global state: ordinary learner credentials must never
    # be able to trigger or acquire the session-level shared-seed bypass.
    from app.auth_routes import _require_master_credential
    _require_master_credential(authorization)
    db.info["allow_shared_resource_seed"] = True
    try:
        return _seed_curated_course_catalog(db)
    finally:
        db.info.pop("allow_shared_resource_seed", None)


def _seed_curated_course_catalog(db: Session):
    """Perform the catalogue write while the caller owns the narrow seed capability."""
    courses_seeded = 0
    lessons_seeded = 0
    catalog = []
    for title, modules in STARTER_COURSES:
        rows = db.scalars(select(Resource).where(Resource.resource_type == "course", Resource.title == title)).all()
        course = next((row for row in rows if row.owner_id is None), None)
        if course is None:
            course = Resource(
                resource_type="course", title=title, status="active", owner_id=None,
                payload={
                    "description": "Platform-curated, fundamentals-to-practice curriculum. Each module includes a seven-stage learning guide and an engineering deliverable.",
                    "level": "beginner-to-advanced", "tags": ["platform-catalog", "capability-based"],
                    "version": 1, "generated_by": "platform-course-catalog", "catalog_owned": True,
                    "created_at": now(), "updated_at": now(),
                },
            )
            db.add(course)
            db.flush()
            courses_seeded += 1
        blueprint = course_blueprint(title, modules)
        course.payload = {
            **course.payload,
            "curriculum": blueprint,
            "prerequisites": blueprint["prerequisites"],
            "target_outcome": blueprint["target_outcome"],
            "progression_model": blueprint["progression_model"],
            "curriculum_version": blueprint["curriculum_version"],
            "updated_at": now(),
        }
        existing_lessons = lessons_for(db, course.id)
        existing_titles = {item.title.casefold() for item in existing_lessons}
        concept_ids = {item["title"].casefold(): item["id"] for item in blueprint["concept_graph"]["concepts"]
                       if item.get("kind") == "course_concept"}
        for index, module_title in enumerate(modules):
            if module_title.casefold() in existing_titles:
                # Upgrade already-seeded shared lessons in place; do not leave earlier
                # catalogue rows permanently missing the richer curriculum contract.
                existing = next(item for item in existing_lessons if item.title.casefold() == module_title.casefold())
                if existing.owner_id is None and existing.payload.get("generated_by") == "platform-course-catalog":
                    upgraded = _curated_lesson(title, module_title, index)
                    lab = blueprint["labs"][index]
                    upgraded.update({
                        "prerequisites": list(dict.fromkeys([*upgraded.get("prerequisites", []), *blueprint["prerequisites"]])),
                        "engineering_lab": lab,
                        "project_ladder": blueprint["project_ladder"],
                        "capability_outcome": f"Demonstrate: {module_title}",
                        "assessment_evidence": ["independent solution", "edge-case explanation", "reviewed practical artifact"],
                        "curriculum_version": blueprint["curriculum_version"],
                        "concept_id": concept_ids.get(module_title.casefold()),
                    })
                    changed = any(existing.payload.get(key) != value for key, value in upgraded.items())
                    if changed:
                        existing.payload = {**existing.payload, **upgraded, "version": int(existing.payload.get("version", 1)) + 1, "updated_at": now()}
                continue
            lesson_data = _curated_lesson(title, module_title, index)
            lab = blueprint["labs"][index]
            lesson_data.update({
                "prerequisites": list(dict.fromkeys([*lesson_data.get("prerequisites", []), *blueprint["prerequisites"]])),
                "engineering_lab": lab,
                "project_ladder": blueprint["project_ladder"],
                "capability_outcome": f"Demonstrate: {module_title}",
                "assessment_evidence": ["independent solution", "edge-case explanation", "reviewed practical artifact"],
                "curriculum_version": blueprint["curriculum_version"],
                "concept_id": concept_ids.get(module_title.casefold()),
            })
            chapter_order = index // 2
            chapter_title = ("Foundations" if chapter_order == 0 else
                             "Applied Engineering" if chapter_order == 1 else
                             "Capstone & Production")
            payload = {
                **lesson_data, "course_id": course.id, "order": index, "version": 1,
                "chapter_order": chapter_order, "chapter_title": chapter_title,
                "skill_tags": [title, module_title], "generated_by": "platform-course-catalog",
                "created_at": now(), "updated_at": now(),
            }
            db.add(Resource(resource_type="lesson", title=module_title, status="active", owner_id=None, payload=payload))
            lessons_seeded += 1
        course.payload = {
            **course.payload,
            "generated_by": "platform-course-catalog",
            "catalog_owned": True,
            "tags": list(dict.fromkeys([*course.payload.get("tags", []), "platform-catalog", "capability-based"])),
            "updated_at": now(),
        }
        catalog.append({"title": title, "modules": len(modules)})
    db.commit()
    return {"courses_seeded": courses_seeded, "lessons_seeded": lessons_seeded, "catalog": catalog, "idempotent": True}
