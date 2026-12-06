"""Goal- and source-driven Academy learning-path generation."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.academy import ASSESSMENT_PROBLEMS, stage_content
from app.db import get_db
from app.models import Resource
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/academy/generation", tags=["Academy Learning Generation"])


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


class LearningPathGenerateRequest(BaseModel):
    goal: str = Field(min_length=8, max_length=1000)
    target_outcome: str = Field(default="", max_length=800)
    learner_level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    node_count: int = Field(default=6, ge=4, le=12)
    source_document_id: int | None = None


def fallback_nodes(goal: str, level: str, count: int) -> list[dict[str, Any]]:
    stages = [
        ("Foundations and mental models", "Establish the vocabulary, purpose and mental model."),
        ("Core concepts and mechanisms", "Explain the main mechanisms and how their parts interact."),
        ("Tools, patterns and workflows", "Use the tools and common workflows practitioners rely on."),
        ("Applied problem solving", "Apply the concepts to realistic requirements and constraints."),
        ("Testing, debugging and reliability", "Investigate failures, test edge cases and validate results."),
        ("Integrated engineering project", "Combine the skills into a complete, reviewable deliverable."),
        ("Performance and maintainability", "Measure quality and improve the implementation."),
        ("Advanced techniques and trade-offs", "Compare advanced approaches and explain their limitations."),
        ("Production readiness", "Prepare documentation, deployment and operational checks."),
        ("Independent technical review", "Defend design decisions using evidence and test results."),
        ("Portfolio-quality capstone", "Polish a substantial artifact and document individual contribution."),
        ("Career application", "Translate demonstrated work into interview and portfolio evidence."),
    ]
    chosen = stages[:count]
    nodes = []
    for index, (title, objective) in enumerate(chosen):
        project = f"Deliver a tested artifact that demonstrates {title.lower()} for {goal}."
        nodes.append({
            "title": title,
            "objective": f"{objective} Apply it directly to the learning goal: {goal}.",
            "level": level if index < 2 else ("intermediate" if index < 5 else "advanced"),
            "prerequisite_indexes": list(range(max(0, index - 1), index)) if index else [],
            "project": project,
            "domain": "generated-learning-path",
        })
    return nodes


def validate_nodes(raw: Any, goal: str, level: str, count: int) -> list[dict[str, Any]] | None:
    if not isinstance(raw, list) or len(raw) < 4:
        return None
    result = []
    for index, item in enumerate(raw[:count]):
        if not isinstance(item, dict):
            return None
        title = str(item.get("title", "")).strip()[:180]
        objective = str(item.get("objective", "")).strip()[:1200]
        project = str(item.get("project", "")).strip()[:1200]
        if len(title) < 3 or len(objective) < 20 or len(project) < 10:
            return None
        prereqs = item.get("prerequisite_indexes", [])
        if not isinstance(prereqs, list):
            prereqs = []
        valid_prereqs = sorted({int(p) for p in prereqs if isinstance(p, int) and 0 <= p < index})
        item_level = str(item.get("level", level))
        if item_level not in {"beginner", "intermediate", "advanced"}:
            item_level = level
        result.append({
            "title": title,
            "objective": objective,
            "level": item_level,
            "prerequisite_indexes": valid_prereqs,
            "project": project,
            "domain": str(item.get("domain", "generated-learning-path"))[:80],
        })
    return result if len(result) >= 4 else None


@router.post("/learning-path")
def generate_learning_path(
    body: LearningPathGenerateRequest,
    db: Session = Depends(get_db),
    _=Depends(require_local_access),
):
    goal = body.goal.strip()
    if len(goal) < 8:
        raise HTTPException(422, "Learning goal must contain at least eight non-whitespace characters")
    source = None
    source_context = ""
    if body.source_document_id is not None:
        source = db.get(Resource, body.source_document_id)
        if not source or source.resource_type != "knowledge_document":
            raise HTTPException(404, "Source document not found in your Knowledge Library")
        chunks = source.payload.get("chunks", [])[:10]
        source_context = "\n\n".join(
            f"[{source.title} · page {chunk.get('page', 1)}]\n{str(chunk.get('text', ''))[:1200]}"
            for chunk in chunks if isinstance(chunk, dict)
        )[:10000]

    nodes = None
    generation_mode = "deterministic-scaffold"
    path_title = f"{goal[:145]} — Learning Path"
    description = (
        f"A {body.learner_level}-level capability path for {goal}. "
        f"Target outcome: {body.target_outcome.strip() or 'understand, apply, test and demonstrate the capability'}."
    )
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            prompt = (
                "Create a rigorous, progressive engineering learning path. Return JSON with title, description, "
                "and nodes. Each node must contain title, objective, level (beginner/intermediate/advanced), "
                "prerequisite_indexes (only earlier node indexes), project and domain. Progress from foundations "
                "to independent practical capability. Include observable outcomes and a meaningful project per node. "
                "Use supplied source excerpts for source-specific facts and do not invent references or certifications."
            )
            generated = complete_json(prompt, str({
                "goal": goal, "target_outcome": body.target_outcome,
                "learner_level": body.learner_level, "node_count": body.node_count,
                "source_excerpts": source_context,
            }), max_tokens=4000)
            nodes = validate_nodes(generated.get("nodes"), goal, body.learner_level, body.node_count)
            if nodes:
                path_title = str(generated.get("title", path_title)).strip()[:180] or path_title
                description = str(generated.get("description", description)).strip()[:3000] or description
                generation_mode = "configured-model-structured-generation"
    except Exception:
        nodes = None

    if nodes is None:
        nodes = fallback_nodes(goal, body.learner_level, body.node_count)

    stamp = now()
    path = Resource(
        resource_type="learning_path",
        title=path_title,
        status="active",
        payload={
            "description": description,
            "node_ids": [],
            "version": 1,
            "generated_by": "academy-learning-path-generator",
            "generation_mode": generation_mode,
            "learning_goal": goal,
            "target_outcome": body.target_outcome.strip(),
            "learner_level": body.learner_level,
            "source_document_id": source.id if source else None,
            "source_document_title": source.title if source else None,
            "created_at": stamp,
            "updated_at": stamp,
        },
    )
    db.add(path)
    db.flush()

    node_ids = []
    for index, item in enumerate(nodes):
        title = item["title"]
        objective = item["objective"]
        project = item["project"]
        domain = item["domain"]
        payload = {
            "path_id": path.id,
            "order": index,
            "objective": objective,
            "level": item["level"],
            "prerequisite_indexes": item["prerequisite_indexes"],
            "project": project,
            "domain": domain,
            "stages": {key: False for key in ("understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate")},
            "stage_content": stage_content(title, objective, project),
            "submission": None,
            "unlocked": not bool(item["prerequisite_indexes"]),
            "assessment_problem_id": ASSESSMENT_PROBLEMS.get(title),
            "assessment": None,
            "xp": 100 + index * 25,
            "generated_by": "academy-learning-path-generator",
            "generation_mode": generation_mode,
            "source_document_id": source.id if source else None,
            "source_excerpt": (
                str(source.payload.get("chunks", [])[index % len(source.payload.get("chunks", []))].get("text", ""))[:1200]
                if source and source.payload.get("chunks") else None
            ),
        }
        node = Resource(
            resource_type="skill",
            title=title,
            status="available" if not item["prerequisite_indexes"] else "locked",
            payload=payload,
        )
        db.add(node)
        db.flush()
        node_ids.append(node.id)

    path.payload = {**path.payload, "node_ids": node_ids, "updated_at": now()}
    db.commit()
    db.refresh(path)
    return {
        "id": path.id,
        "title": path.title,
        "description": path.payload["description"],
        "node_count": len(node_ids),
        "node_ids": node_ids,
        "generation_mode": generation_mode,
        "source_document": {"id": source.id, "title": source.title} if source else None,
        "notice": "Generated learning paths are drafts. Review the sequence and complete practical evidence before treating a skill as demonstrated.",
    }
