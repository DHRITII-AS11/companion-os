"""Cross-module intelligence, knowledge graph, adaptive learning and project telemetry.

The hub deliberately composes existing domain records instead of duplicating their
source-of-truth data. New records use typed Resource namespaces until dedicated
bounded domain tables are justified by scale.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource, Memory, Conversation, Workflow
from app.security import require_local_access, reject_secret_fields

router = APIRouter(prefix="/api/v1/intelligence", tags=["Companion Intelligence"])


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resource(db: Session, kind: str, title: str, payload: dict[str, Any], status: str = "active") -> Resource:
    reject_secret_fields(payload)
    row = Resource(resource_type=kind, title=title[:240], status=status, payload=payload)
    db.add(row)
    db.flush()
    return row


class GraphNodeInput(BaseModel):
    key: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_.:-]+$")
    label: str = Field(min_length=1, max_length=180)
    kind: str = Field(default="concept", max_length=48)
    description: str = Field(default="", max_length=2000)
    metadata: dict[str, Any] = Field(default_factory=dict, max_length=30)


class GraphEdgeInput(BaseModel):
    source: str = Field(min_length=1, max_length=100)
    target: str = Field(min_length=1, max_length=100)
    relation: str = Field(default="related_to", max_length=48)
    weight: float = Field(default=1.0, ge=0, le=1)


class LearningEvidenceInput(BaseModel):
    skill: str = Field(min_length=1, max_length=120)
    score: float = Field(ge=0, le=100)
    evidence_type: str = Field(default="assessment", max_length=48)
    source_id: str | None = Field(default=None, max_length=120)
    notes: str = Field(default="", max_length=2000)


class ProjectArtifactInput(BaseModel):
    artifact_type: str = Field(min_length=1, max_length=48)
    name: str = Field(min_length=1, max_length=180)
    content: str = Field(default="", max_length=30000)
    status: str = Field(default="draft", max_length=32)
    metadata: dict[str, Any] = Field(default_factory=dict, max_length=30)


@router.get("/context")
def unified_context(limit: int = 8, db: Session = Depends(get_db), _=Depends(require_local_access)):
    """Return a compact, source-attributed snapshot for the companion and agents."""
    limit = min(max(limit, 1), 20)
    memories = db.scalars(select(Memory).order_by(Memory.importance.desc(), Memory.created_at.desc()).limit(limit)).all()
    kinds = ["project", "workspace", "task", "learning_path", "skill", "assessment", "goal", "reminder", "agent_plan"]
    rows = db.scalars(select(Resource).where(Resource.resource_type.in_(kinds)).order_by(Resource.updated_at.desc()).limit(80)).all()
    conversations = db.scalars(select(Conversation).order_by(Conversation.updated_at.desc()).limit(5)).all()
    workflows = db.scalars(select(Workflow).order_by(Workflow.created_at.desc()).limit(5)).all()
    return {
        "generated_at": now_iso(),
        "memories": [{"id": m.id, "category": m.category, "content": m.content, "importance": m.importance, "tags": m.tags or [], "source": "memory_store"} for m in memories],
        "work_items": [{"id": r.id, "type": r.resource_type, "title": r.title, "status": r.status, "payload": r.payload, "source": "resource_store"} for r in rows],
        "recent_conversations": [{"id": c.id, "title": c.title, "updated_at": c.updated_at.isoformat()} for c in conversations],
        "recent_workflows": [{"id": w.id, "title": w.title, "status": w.status, "created_at": w.created_at.isoformat()} for w in workflows],
        "limits": {"memory_limit": limit, "work_item_limit": 80, "conversation_limit": 5, "workflow_limit": 5},
    }


@router.post("/knowledge-graph/nodes")
def upsert_graph_node(body: GraphNodeInput, db: Session = Depends(get_db), _=Depends(require_local_access)):
    existing = db.scalars(select(Resource).where(Resource.resource_type == "knowledge_graph_node")).all()
    row = next((r for r in existing if r.payload.get("key") == body.key), None)
    payload = body.model_dump()
    reject_secret_fields(payload)
    if row:
        row.title = body.label
        row.payload = payload
    else:
        row = _resource(db, "knowledge_graph_node", body.label, payload)
    db.commit()
    return {"id": row.id, **row.payload}


@router.post("/knowledge-graph/edges")
def create_graph_edge(body: GraphEdgeInput, db: Session = Depends(get_db), _=Depends(require_local_access)):
    nodes = db.scalars(select(Resource).where(Resource.resource_type == "knowledge_graph_node")).all()
    keys = {r.payload.get("key") for r in nodes}
    if body.source not in keys or body.target not in keys:
        raise HTTPException(404, "Both source and target nodes must exist before creating an edge.")
    edges = db.scalars(select(Resource).where(Resource.resource_type == "knowledge_graph_edge")).all()
    duplicate = next((r for r in edges if r.payload.get("source") == body.source and r.payload.get("target") == body.target and r.payload.get("relation") == body.relation), None)
    if duplicate:
        reject_secret_fields(body.model_dump())
        duplicate.payload = body.model_dump()
        row = duplicate
    else:
        row = _resource(db, "knowledge_graph_edge", f"{body.source} {body.relation} {body.target}", body.model_dump())
    db.commit()
    return {"id": row.id, **row.payload}


@router.get("/knowledge-graph")
def read_knowledge_graph(db: Session = Depends(get_db), _=Depends(require_local_access)):
    nodes = db.scalars(select(Resource).where(Resource.resource_type == "knowledge_graph_node").order_by(Resource.title)).all()
    edges = db.scalars(select(Resource).where(Resource.resource_type == "knowledge_graph_edge").order_by(Resource.id)).all()
    return {"nodes": [{"id": n.id, **n.payload} for n in nodes], "edges": [{"id": e.id, **e.payload} for e in edges]}


@router.post("/learning/evidence")
def record_learning_evidence(body: LearningEvidenceInput, db: Session = Depends(get_db), _=Depends(require_local_access)):
    payload = {**body.model_dump(), "recorded_at": now_iso()}
    row = _resource(db, "learning_evidence", f"{body.skill}: {body.score:g}%", payload, "completed")
    db.commit()
    return {"id": row.id, **row.payload}


@router.get("/learning/adaptive-plan")
def adaptive_learning_plan(skill: str | None = None, db: Session = Depends(get_db), _=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "learning_evidence").order_by(Resource.created_at.desc()).limit(300)).all()
    grouped: dict[str, list[float]] = {}
    for row in rows:
        key = row.payload.get("skill", "Unknown")
        if skill and key.casefold() != skill.casefold():
            continue
        grouped.setdefault(key, []).append(float(row.payload.get("score", 0)))
    plan = []
    for name, scores in grouped.items():
        recent = scores[:5]
        average = round(sum(recent) / len(recent), 1)
        if average < 60:
            action, priority = "reteach_and_guided_practice", "high"
        elif average < 80:
            action, priority = "targeted_practice_and_reassessment", "medium"
        else:
            action, priority = "spaced_retrieval_and_transfer_project", "low"
        plan.append({"skill": name, "recent_average": average, "sample_count": len(recent), "recommended_action": action, "priority": priority, "confidence": "low" if len(recent) < 2 else "moderate"})
    plan.sort(key=lambda x: (x["priority"] != "high", x["recent_average"]))
    return {"generated_at": now_iso(), "method": "mean_of_up_to_five_most_recent_recorded_scores", "plans": plan, "disclaimer": "Recommendations are heuristic and only as reliable as recorded evidence; they are not a validated psychometric mastery measure."}


@router.post("/projects/{project_id}/artifacts")
def attach_project_artifact(project_id: int, body: ProjectArtifactInput, db: Session = Depends(get_db), _=Depends(require_local_access)):
    project = db.get(Resource, project_id)
    if not project or project.resource_type not in {"project", "project_forge", "engineering_project"}:
        raise HTTPException(404, "Project not found.")
    row = _resource(db, "project_artifact", body.name, {"project_id": project_id, **body.model_dump(), "created_at": now_iso()}, body.status)
    db.commit()
    return {"id": row.id, "project_id": project_id, **row.payload}


@router.get("/projects/{project_id}/artifacts")
def list_project_artifacts(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    project = db.get(Resource, project_id)
    if not project or project.resource_type not in {"project", "project_forge", "engineering_project"}:
        raise HTTPException(404, "Project not found.")
    rows = db.scalars(select(Resource).where(Resource.resource_type == "project_artifact").order_by(Resource.created_at.desc())).all()
    return [{"id": r.id, **r.payload} for r in rows if r.payload.get("project_id") == project_id]


@router.get("/agents/operations")
def agent_operations(db: Session = Depends(get_db), _=Depends(require_local_access)):
    """Operational view over persisted plans and tool executions; no execution is triggered."""
    plans = db.scalars(select(Resource).where(Resource.resource_type == "agent_plan").order_by(Resource.created_at.desc()).limit(50)).all()
    executions = db.scalars(select(Resource).where(Resource.resource_type == "agent_tool_execution").order_by(Resource.created_at.desc()).limit(100)).all()
    statuses: dict[str, int] = {}
    for plan in plans:
        status = str(plan.status or "unknown")
        statuses[status] = statuses.get(status, 0) + 1
    failed = [row for row in executions if row.status in {"failed", "error"} or row.payload.get("status") in {"failed", "error"}]
    return {
        "generated_at": now_iso(), "plan_count": len(plans), "plan_status_counts": statuses,
        "recent_plans": [{"id": p.id, "title": p.title, "status": p.status, "agent": p.payload.get("agent_key"), "updated_at": p.updated_at.isoformat() if p.updated_at else None} for p in plans[:15]],
        "tool_execution_count": len(executions), "recent_failures": [{"id": x.id, "title": x.title, "status": x.status, "payload": x.payload} for x in failed[:10]],
        "execution_policy": "Existing permission-scoped tool allowlists and explicit confirmation remain authoritative; this endpoint is read-only."
    }


@router.get("/recommendations")
def next_actions(db: Session = Depends(get_db), _=Depends(require_local_access)):
    """Deterministic, explainable recommendations; never performs actions."""
    recommendations = []
    reminders = db.scalars(select(Resource).where(Resource.resource_type == "reminder", Resource.status == "active")).all()
    for row in reminders:
        if row.payload.get("due_at") and row.payload.get("notified") is not True:
            recommendations.append({"action": "review_reminder", "title": row.title, "reason": "An active reminder has not been materialized as a notification.", "source_id": row.id, "confidence": "high"})
    evidence = db.scalars(select(Resource).where(Resource.resource_type == "learning_evidence").order_by(Resource.created_at.desc()).limit(100)).all()
    latest: dict[str, float] = {}
    for row in evidence:
        latest.setdefault(row.payload.get("skill", "Unknown"), float(row.payload.get("score", 0)))
    for skill, score in latest.items():
        if score < 60:
            recommendations.append({"action": "practice_skill", "title": f"Review {skill}", "reason": f"Most recent recorded score was {score:g}%.", "confidence": "moderate"})
    workflows = db.scalars(select(Workflow).where(Workflow.status.in_(["queued", "running", "needs_approval"])).order_by(Workflow.created_at)).all()
    for workflow in workflows:
        recommendations.append({"action": "continue_workflow", "title": workflow.title, "reason": f"Workflow is {workflow.status}.", "source_id": workflow.id, "confidence": "high"})
    return {"generated_at": now_iso(), "recommendations": recommendations[:20], "side_effects": False}




class MemoryMetadataInput(BaseModel):
    confidence: float = Field(default=0.7, ge=0, le=1)
    source: str = Field(default="user_entered", max_length=80)
    verified_at: str | None = Field(default=None, max_length=80)
    review_after: str | None = Field(default=None, max_length=80)
    supersedes_memory_id: int | None = Field(default=None, ge=1)
    note: str = Field(default="", max_length=1000)


@router.put("/memory/{memory_id}/metadata")
def annotate_memory(memory_id: int, body: MemoryMetadataInput, db: Session = Depends(get_db), _=Depends(require_local_access)):
    memory = db.get(Memory, memory_id)
    if not memory:
        raise HTTPException(404, "Memory not found.")
    if body.supersedes_memory_id and not db.get(Memory, body.supersedes_memory_id):
        raise HTTPException(404, "Referenced prior memory was not found.")
    existing = db.scalars(select(Resource).where(Resource.resource_type == "memory_metadata")).all()
    row = next((item for item in existing if item.payload.get("memory_id") == memory_id), None)
    payload = {"memory_id": memory_id, **body.model_dump(), "updated_at": now_iso()}
    reject_secret_fields(payload)
    if row:
        row.payload = payload
    else:
        row = _resource(db, "memory_metadata", f"Memory metadata #{memory_id}", payload)
    db.commit()
    return {"id": row.id, **row.payload}


@router.get("/operations/export")
def export_local_data(db: Session = Depends(get_db), _=Depends(require_local_access)):
    """Logical JSON backup; credentials and integration secrets are never exported."""
    resources = db.scalars(select(Resource).order_by(Resource.id)).all()
    memories = db.scalars(select(Memory).order_by(Memory.id)).all()
    conversations = db.scalars(select(Conversation).order_by(Conversation.id)).all()
    workflows = db.scalars(select(Workflow).order_by(Workflow.id)).all()
    return {
        "format": "companion-os-logical-backup-v1", "exported_at": now_iso(),
        "resources": [{"id": r.id, "type": r.resource_type, "title": r.title, "status": r.status, "payload": r.payload, "created_at": r.created_at.isoformat() if r.created_at else None} for r in resources if r.resource_type not in {"integration_secret", "oauth_state", "payment_event", "webhook_event"}],
        "memories": [{"id": m.id, "category": m.category, "content": m.content, "importance": m.importance, "tags": m.tags or [], "created_at": m.created_at.isoformat() if m.created_at else None} for m in memories],
        "conversations": [{"id": c.id, "title": c.title, "messages": [{"role": x.role, "content": x.content, "created_at": x.created_at.isoformat() if x.created_at else None} for x in c.messages]} for c in conversations],
        "workflows": [{"id": w.id, "title": w.title, "objective": w.objective, "status": w.status, "plan": w.plan, "result": w.result} for w in workflows],
        "warning": "This logical export is not a database restore image. Store it securely; it may contain personal conversations and project data."
    }


@router.get("/operations/health")
def operations_health(db: Session = Depends(get_db), _=Depends(require_local_access)):
    # Select a mapped ORM column so the principal-session SQL guard remains active.
    db.scalar(select(Resource.id).limit(1))
    counts = {}
    for kind in ["knowledge_graph_node", "knowledge_graph_edge", "learning_evidence", "project_artifact", "memory_metadata"]:
        counts[kind] = len(db.scalars(select(Resource.id).where(Resource.resource_type == kind)).all())
    return {"status": "ok", "database": "reachable", "checked_at": now_iso(), "record_counts": counts}
