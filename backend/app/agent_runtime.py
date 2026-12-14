"""Explicit, permission-scoped specialist tool execution.

Tools are local, bounded application operations. No arbitrary shell, filesystem,
network, payment or publishing side effects are exposed through this registry.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, or_, update
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource, Memory
from app.security import require_local_access, reject_secret_fields
from app.analytics import growth_insights
from app.catalog import AGENTS
from app.llm import complete_json, model_is_configured

router = APIRouter(prefix="/api/v1/agents", tags=["Agent Runtime"])

READ_TOOLS = {"resource.search", "memory.search", "analytics.growth", "academy.paths"}
TOOL_PERMISSIONS = {
    "research": READ_TOOLS | {"creator.draft.create"},
    "tutor": READ_TOOLS | {"academy.course.create", "reminder.create"},
    "problem_solver": READ_TOOLS,
    "engineer": READ_TOOLS | {"workspace.create", "workspace.task.create", "reminder.create"},
    "debugger": READ_TOOLS | {"workspace.create", "workspace.task.create"},
    "career": READ_TOOLS | {"workspace.create", "workspace.task.create", "goal.create", "reminder.create"},
    "creator": READ_TOOLS | {"creator.draft.create"},
    "reviewer": READ_TOOLS,
}

class ToolInvocation(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)
    confirm: bool = False


class AgentPlanProposal(BaseModel):
    objective: str = Field(min_length=10, max_length=4000)


class AgentPlanStepInput(BaseModel):
    tool: str = Field(min_length=3, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)


class AgentPlanCreate(BaseModel):
    agent_key: str = Field(min_length=2, max_length=64)
    objective: str = Field(min_length=10, max_length=4000)
    steps: list[AgentPlanStepInput] = Field(min_length=1, max_length=8)


class AgentPlanExecute(BaseModel):
    confirm: bool = False


class AgentPlanStepPatch(BaseModel):
    arguments: dict[str, Any] = Field(max_length=20)


def _validate_plan_steps(agent_key: str, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    allowed = TOOL_PERMISSIONS.get(agent_key, set())
    cleaned = []
    for item in steps[:8]:
        tool = item.get("tool")
        arguments = item.get("arguments", {})
        if tool not in allowed:
            raise HTTPException(403, f"{agent_key} is not permitted to invoke {tool!r}")
        if not isinstance(arguments, dict) or len(arguments) > 20:
            raise HTTPException(422, "Each tool step must contain at most 20 named arguments")
        reject_secret_fields(arguments)
        cleaned.append({"step_id": str(uuid.uuid4()), "tool": tool, "arguments": arguments,
                        "status": "proposed", "attempts": 0, "result": None, "error": None})
    return cleaned


def _propose_read_plan(agent_key: str, objective: str) -> tuple[list[dict[str, Any]], str]:
    allowed_read = sorted(TOOL_PERMISSIONS.get(agent_key, set()) & READ_TOOLS)
    if not allowed_read:
        return [], "no-read-tools-available"
    default = [({"tool": "resource.search", "arguments": {"query": objective}})] if "resource.search" in allowed_read else []
    if agent_key in {"research", "debugger", "tutor"} and "memory.search" in allowed_read:
        default.append({"tool": "memory.search", "arguments": {"query": objective}})
    if agent_key in {"research", "career", "engineer"} and "analytics.growth" in allowed_read:
        default.append({"tool": "analytics.growth", "arguments": {}})
    if agent_key == "tutor" and "academy.paths" in allowed_read:
        default.append({"tool": "academy.paths", "arguments": {}})
    source = "deterministic-read-only-proposal"
    if model_is_configured():
        try:
            generated = complete_json(
                "Propose a short local tool plan for the requested specialist. Only use the supplied allowed read-only tools. Never propose writes, shell commands, arbitrary network access, publishing, payments or credentials. Return JSON {steps:[{tool:string,arguments:object}]}. Each step must be directly relevant and arguments must be bounded.",
                __import__("json").dumps({"agent": agent_key, "objective": objective, "allowed_tools": allowed_read}, ensure_ascii=False),
                max_tokens=600,
            )
            candidate = generated.get("steps")
            if isinstance(candidate, list) and 1 <= len(candidate) <= 8:
                proposed = _validate_plan_steps(agent_key, candidate)
                if all(step["tool"] in READ_TOOLS for step in proposed):
                    return proposed, "configured-model-read-only-proposal"
        except Exception:
            pass
    return _validate_plan_steps(agent_key, default), source


def _plan_view(row: Resource) -> dict[str, Any]:
    return {"id": row.id, "agent_key": row.payload.get("agent_key"), "objective": row.payload.get("objective"),
            "status": row.status, "steps": row.payload.get("steps", []), "proposal_source": row.payload.get("proposal_source"),
            "created_at": row.payload.get("created_at"), "updated_at": row.payload.get("updated_at"),
            "last_error": row.payload.get("last_error")}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _terms(query: str) -> list[str]:
    return [item for item in __import__("re").findall(r"[A-Za-z0-9+#.-]{2,}", query.lower())[:8]]


def _resource_search(db: Session, query: str) -> list[dict[str, Any]]:
    terms = _terms(query)
    if not terms:
        return []
    rows = db.scalars(select(Resource).where(or_(*[Resource.title.ilike(f"%{term}%") for term in terms])).order_by(Resource.updated_at.desc()).limit(12)).all()
    return [{"id": r.id, "type": r.resource_type, "title": r.title, "status": r.status} for r in rows]


def _memory_search(db: Session, query: str) -> list[dict[str, Any]]:
    terms = _terms(query)
    if not terms:
        return []
    rows = db.scalars(select(Memory).where(or_(*[Memory.content.ilike(f"%{term}%") for term in terms])).order_by(Memory.importance.desc()).limit(8)).all()
    return [{"id": r.id, "category": r.category, "content": r.content[:600], "importance": r.importance} for r in rows]


def _execute(db: Session, tool: str, args: dict[str, Any]) -> dict[str, Any]:
    if tool == "resource.search":
        query = str(args.get("query", ""))[:500]
        return {"items": _resource_search(db, query)}
    if tool == "memory.search":
        query = str(args.get("query", ""))[:500]
        return {"items": _memory_search(db, query)}
    if tool == "analytics.growth":
        return growth_insights(db)
    if tool == "academy.paths":
        paths = db.scalars(select(Resource).where(Resource.resource_type == "learning_path").order_by(Resource.id)).all()
        return {"paths": [{"id": p.id, "title": p.title, "description": p.payload.get("description"), "skills": len(p.payload.get("node_ids", []))} for p in paths]}
    if tool == "workspace.create":
        title = str(args.get("title", "")).strip()
        description = str(args.get("description", "")).strip()
        if not 3 <= len(title) <= 180 or len(description) > 4000:
            raise ValueError("Workspace title must be 3–180 characters and description at most 4,000")
        row = Resource(resource_type="workspace", title=title, status="active", payload={"description": description, "created_by_agent": True, "created_at": _now()})
    elif tool == "goal.create":
        title = str(args.get("title", "")).strip()
        target = str(args.get("target", "")).strip()
        due_date = str(args.get("due_date", "")).strip()
        if not 3 <= len(title) <= 180 or not 5 <= len(target) <= 2000 or len(due_date) > 40:
            raise ValueError("Goal title, measurable target or due date is invalid")
        row = Resource(resource_type="goal", title=title, status="active", payload={"target": target, "due_date": due_date or None, "created_by_agent": True, "created_at": _now()})
    elif tool == "reminder.create":
        title = str(args.get("title", "")).strip()
        due_at = str(args.get("due_at", "")).strip()
        note = str(args.get("note", "")).strip()
        try:
            parsed_due = datetime.fromisoformat(due_at.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("Reminder due_at must be an ISO-8601 datetime with timezone") from exc
        if parsed_due.tzinfo is None or not 3 <= len(title) <= 180 or len(note) > 2000:
            raise ValueError("Reminder title, timezone-aware due_at or note is invalid")
        row = Resource(resource_type="reminder", title=title, status="active", payload={"due_at": parsed_due.isoformat(), "message": note or title, "created_by_agent": True, "created_at": _now()})
    elif tool == "workspace.task.create":
        workspace_id = args.get("workspace_id")
        if not isinstance(workspace_id, int):
            raise ValueError("workspace_id must be an integer")
        workspace = db.get(Resource, workspace_id)
        if not workspace or workspace.resource_type != "workspace":
            raise ValueError("The target workspace does not exist")
        title = str(args.get("title", "")).strip()
        description = str(args.get("description", "")).strip()
        if not 3 <= len(title) <= 180 or len(description) > 4000:
            raise ValueError("Task title must be 3–180 characters and description at most 4,000")
        row = Resource(resource_type="task", title=title, status="todo", payload={"workspace_id": workspace_id, "description": description, "created_by_agent": True, "created_at": _now()})
    elif tool == "academy.course.create":
        title = str(args.get("title", "")).strip()
        objective = str(args.get("objective", "")).strip()
        modules = args.get("modules", [])
        if not 3 <= len(title) <= 180 or not 10 <= len(objective) <= 2000 or not isinstance(modules, list) or len(modules) > 30 or any(not isinstance(x, str) or not x.strip() or len(x) > 180 for x in modules):
            raise ValueError("Course title, objective or module list is invalid")
        row = Resource(resource_type="course", title=title, status="active", payload={"objective": objective, "modules": modules, "created_by_agent": True, "created_at": _now()})
    elif tool == "creator.draft.create":
        title = str(args.get("title", "")).strip()
        platform = str(args.get("platform", "")).strip()
        body = str(args.get("body", "")).strip()
        if not 3 <= len(title) <= 180 or platform not in {"LinkedIn", "YouTube", "Instagram", "X", "Blog", "General"} or not 20 <= len(body) <= 12000:
            raise ValueError("Draft title, platform or body is invalid")
        row = Resource(resource_type="content_draft", title=title, status="draft", payload={"platform": platform, "body": body, "editorial_state": "draft", "created_by_agent": True, "created_at": _now(), "publication_state": "not_published"})
    else:
        raise ValueError("Unknown tool")
    db.add(row)
    db.flush()
    return {"id": row.id, "type": row.resource_type, "title": row.title, "status": row.status}


@router.post("/{agent_key}/plans/propose")
def propose_plan(agent_key: str, body: AgentPlanProposal, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if agent_key not in AGENTS:
        raise HTTPException(404, "Agent not found")
    steps, source = _propose_read_plan(agent_key, body.objective.strip())
    if not steps:
        raise HTTPException(409, "This specialist has no available read-only tools for a plan proposal")
    stamp = _now()
    row = Resource(resource_type="agent_plan", title=f"{agent_key}: {body.objective[:150]}", status="proposed",
                   payload={"agent_key": agent_key, "objective": body.objective.strip(), "steps": steps,
                            "proposal_source": source, "created_at": stamp, "updated_at": stamp,
                            "execution_mode": "sequential-checkpointed", "requires_explicit_confirmation": True})
    db.add(row); db.commit(); db.refresh(row)
    return _plan_view(row)


@router.post("/plans")
def create_plan(body: AgentPlanCreate, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if body.agent_key not in AGENTS:
        raise HTTPException(404, "Agent not found")
    steps = _validate_plan_steps(body.agent_key, [item.model_dump() for item in body.steps])
    stamp = _now()
    row = Resource(resource_type="agent_plan", title=f"{body.agent_key}: {body.objective[:150]}", status="proposed",
                   payload={"agent_key": body.agent_key, "objective": body.objective.strip(), "steps": steps,
                            "proposal_source": "user-reviewed-plan", "created_at": stamp, "updated_at": stamp,
                            "execution_mode": "sequential-checkpointed", "requires_explicit_confirmation": True})
    db.add(row); db.commit(); db.refresh(row)
    return _plan_view(row)


@router.get("/registry")
def list_registry(_=Depends(require_local_access)):
    """Expose the specialist catalogue and its effective capabilities."""
    return [{"key": key, "name": value["name"], "scope": value["scope"],
             "tools": [{"name": tool, "permission": "read" if tool in READ_TOOLS else "write"}
                       for tool in sorted(TOOL_PERMISSIONS.get(key, set()))]}
            for key, value in AGENTS.items()]


@router.get("/plans")
def list_plans(db: Session = Depends(get_db), _=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "agent_plan").order_by(Resource.updated_at.desc()).limit(100)).all()
    return [_plan_view(row) for row in rows]


@router.get("/plans/{plan_id}")
def get_plan(plan_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = db.get(Resource, plan_id)
    if not row or row.resource_type != "agent_plan":
        raise HTTPException(404, "Agent plan not found")
    return _plan_view(row)


@router.patch("/plans/{plan_id}/steps/{step_id}")
def update_plan_step(plan_id: int, step_id: str, body: AgentPlanStepPatch, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = db.get(Resource, plan_id)
    if not row or row.resource_type != "agent_plan":
        raise HTTPException(404, "Agent plan not found")
    if row.status not in {"proposed", "blocked"}:
        raise HTTPException(409, "Only proposed or blocked plans can be edited")
    payload = dict(row.payload); steps = list(payload.get("steps", []))
    step = next((item for item in steps if item.get("step_id") == step_id), None)
    if not step:
        raise HTTPException(404, "Plan step not found")
    if step.get("status") == "completed":
        raise HTTPException(409, "Completed checkpoints are immutable")
    if step.get("tool") not in TOOL_PERMISSIONS.get(payload.get("agent_key"), set()):
        raise HTTPException(403, "Tool is no longer permitted for this specialist")
    reject_secret_fields(body.arguments)
    step.update({"arguments": body.arguments, "status": "proposed", "error": None})
    payload.update({"steps": steps, "last_error": None, "updated_at": _now()})
    changed = db.execute(update(Resource).where(
        Resource.id == plan_id, Resource.resource_type == "agent_plan",
        Resource.status.in_(["proposed", "blocked"]),
        Resource.updated_at == row.updated_at
    ).values(payload=payload, status="proposed").execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Plan state changed while the checkpoint was being edited; reload and retry")
    db.commit(); db.expire(row); db.refresh(row)
    return _plan_view(row)


def _cas_plan_checkpoint(db: Session, row: Resource, payload: dict[str, Any], status: str) -> bool:
    """Commit one checkpoint only if this worker still owns the current plan version.

    Local tool writes and their audit row share this transaction with the checkpoint,
    so a worker whose lease was recovered cannot commit a late side effect.
    """
    if status == "running":
        payload["execution_heartbeat_at"] = _now()
    changed = db.execute(update(Resource).where(
        Resource.id == row.id,
        Resource.resource_type == "agent_plan",
        Resource.status == "running",
        Resource.updated_at == row.updated_at,
    ).values(status=status, payload=payload).execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        return False
    db.commit()
    db.expire(row)
    db.refresh(row)
    return True


@router.post("/plans/{plan_id}/execute")
def execute_plan(plan_id: int, body: AgentPlanExecute, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = db.get(Resource, plan_id)
    if not row or row.resource_type != "agent_plan":
        raise HTTPException(404, "Agent plan not found")
    if not body.confirm:
        raise HTTPException(409, "Explicit confirmation is required before executing this plan")
    if row.status == "completed":
        return _plan_view(row)
    if row.status == "cancelled":
        raise HTTPException(409, "Cancelled plans cannot be executed")
    if row.status == "running":
        raise HTTPException(409, "This plan already has an active execution; use recovery only after its lease expires")
    if row.status not in {"proposed", "blocked"}:
        raise HTTPException(409, f"Plan cannot execute from state: {row.status}")

    payload = dict(row.payload)
    payload["last_error"] = None
    payload["execution_started_at"] = _now()
    payload["execution_heartbeat_at"] = _now()
    payload["updated_at"] = _now()
    claim = db.execute(update(Resource).where(
        Resource.id == plan_id,
        Resource.resource_type == "agent_plan",
        Resource.status.in_(["proposed", "blocked"]),
        Resource.updated_at == row.updated_at,
    ).values(status="running", payload=payload).execution_options(synchronize_session=False))
    if claim.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Plan was claimed by another execution request; reload its current state")
    db.commit()
    db.expire(row)
    db.refresh(row)

    while True:
        payload = dict(row.payload)
        steps = list(payload.get("steps", []))
        index = next((i for i, item in enumerate(steps) if item.get("status") != "completed"), None)
        if index is None:
            payload["last_error"] = None
            payload.pop("execution_started_at", None)
            payload.pop("execution_heartbeat_at", None)
            payload["updated_at"] = _now()
            changed = _cas_plan_checkpoint(db, row, payload, "completed")
            if not changed:
                raise HTTPException(409, "Execution lease changed before finalization; reload the current plan")
            return _plan_view(row)

        step = steps[index]
        if step.get("tool") not in TOOL_PERMISSIONS.get(payload.get("agent_key"), set()):
            step.update({"status": "failed", "error": "Tool permission changed after proposal."})
            payload["steps"] = steps
            payload["last_error"] = step["error"]
            payload.pop("execution_started_at", None)
            payload.pop("execution_heartbeat_at", None)
            payload["updated_at"] = _now()
            if not _cas_plan_checkpoint(db, row, payload, "blocked"):
                raise HTTPException(409, "Execution lease changed while validating a tool; reload the current plan")
            return _plan_view(row)

        step["status"] = "running"
        step["attempts"] = int(step.get("attempts", 0)) + 1
        payload["steps"] = steps
        payload["updated_at"] = _now()
        if not _cas_plan_checkpoint(db, row, payload, "running"):
            raise HTTPException(409, "Execution lease changed before this step started; reload the current plan")

        try:
            result = _execute(db, step["tool"], step.get("arguments", {}))
            audit = Resource(
                resource_type="agent_tool_execution",
                title=f"{payload['agent_key']}: {step['tool']}",
                status="completed",
                payload={
                    "agent_key": payload["agent_key"],
                    "tool": step["tool"],
                    "permission": "read" if step["tool"] in READ_TOOLS else "write",
                    "result_id": result.get("id"),
                    "plan_id": row.id,
                    "step_id": step["step_id"],
                    "executed_at": _now(),
                },
            )
            db.add(audit)
            db.flush()
            step.update({
                "status": "completed",
                "result": result,
                "audit_id": audit.id,
                "completed_at": _now(),
                "error": None,
            })
            payload["steps"] = steps
            payload["updated_at"] = _now()
            if not _cas_plan_checkpoint(db, row, payload, "running"):
                # Roll back the local tool write and audit together with the stale checkpoint.
                raise HTTPException(409, "Execution lease changed while committing a step; its local write was rolled back")
        except HTTPException:
            db.rollback()
            raise
        except Exception as exc:
            db.rollback()
            row = db.get(Resource, plan_id)
            if not row or row.status != "running":
                raise HTTPException(409, "Execution lease changed after a step error; reload the current plan")
            payload = dict(row.payload)
            steps = list(payload.get("steps", []))
            failed_step = next((item for item in steps if item.get("step_id") == step["step_id"]), None)
            if failed_step is None:
                raise HTTPException(409, "The failed checkpoint no longer exists; reload the current plan")
            failed_step.update({"status": "failed", "error": type(exc).__name__, "failed_at": _now()})
            payload["steps"] = steps
            payload["last_error"] = f"Step {index + 1} failed ({type(exc).__name__}); completed checkpoints were retained."
            payload.pop("execution_started_at", None)
            payload.pop("execution_heartbeat_at", None)
            payload["updated_at"] = _now()
            if not _cas_plan_checkpoint(db, row, payload, "blocked"):
                raise HTTPException(409, "Execution lease changed while recording the failure; reload the current plan")
            return _plan_view(row)


@router.post("/plans/{plan_id}/recover")
def recover_plan(plan_id: int, body: AgentPlanExecute, db: Session = Depends(get_db), _=Depends(require_local_access)):
    """Convert an abandoned execution lease into a reviewable blocked checkpoint.

    Recovery never replays a side effect automatically. The operator must inspect and
    explicitly retry the failed step after confirming whether its side effect occurred.
    """
    row = db.get(Resource, plan_id)
    if not row or row.resource_type != "agent_plan":
        raise HTTPException(404, "Agent plan not found")
    if not body.confirm:
        raise HTTPException(409, "Explicit confirmation is required to recover an interrupted plan")
    if row.status != "running":
        raise HTTPException(409, "Only a running plan can be recovered")
    started = row.payload.get("execution_heartbeat_at") or row.payload.get("execution_started_at")
    try:
        lease_started = datetime.fromisoformat(str(started))
        if lease_started.tzinfo is None:
            lease_started = lease_started.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        raise HTTPException(409, "Execution lease timestamp is missing or invalid; manual inspection is required")
    age = (datetime.now(timezone.utc) - lease_started).total_seconds()
    if age < 300:
        raise HTTPException(409, "Execution lease has not expired; wait at least five minutes before recovery")
    payload = dict(row.payload)
    steps = list(payload.get("steps", []))
    running = next((step for step in steps if step.get("status") == "running"), None)
    if running:
        running.update({"status": "failed", "error": "Execution lease expired; inspect possible side effects before retrying.", "failed_at": _now()})
    payload.update({"steps": steps, "last_error": "Execution lease expired. No automatic replay was performed; review the checkpoint before retrying.", "recovered_at": _now(), "updated_at": _now()})
    payload.pop("execution_started_at", None)
    payload.pop("execution_heartbeat_at", None)
    changed = db.execute(update(Resource).where(
        Resource.id == plan_id, Resource.resource_type == "agent_plan",
        Resource.status == "running",
        Resource.updated_at == row.updated_at
    ).values(payload=payload, status="blocked").execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Plan state changed during recovery; reload its current checkpoint")
    db.commit(); db.expire(row); db.refresh(row)
    return _plan_view(row)


@router.post("/plans/{plan_id}/cancel")
def cancel_plan(plan_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = db.get(Resource, plan_id)
    if not row or row.resource_type != "agent_plan":
        raise HTTPException(404, "Agent plan not found")
    if row.status not in {"proposed", "blocked"}:
        raise HTTPException(409, "Only proposed or blocked plans can be cancelled")
    payload = {**row.payload, "updated_at": _now()}
    changed = db.execute(update(Resource).where(
        Resource.id == plan_id, Resource.resource_type == "agent_plan",
        Resource.status.in_(["proposed", "blocked"]),
        Resource.updated_at == row.updated_at
    ).values(status="cancelled", payload=payload).execution_options(synchronize_session=False))
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Plan state changed before cancellation; reload its current state")
    db.commit(); db.expire(row); db.refresh(row)
    return _plan_view(row)


@router.get("/tools")
def list_tools(_=Depends(require_local_access)):
    descriptions = {
        "resource.search": "Search local resource titles.",
        "memory.search": "Search saved memory text.",
        "analytics.growth": "Read local growth analytics.",
        "academy.paths": "List Academy learning paths.",
        "workspace.create": "Create a workspace with a bounded description.",
        "workspace.task.create": "Create a task in an existing workspace.",
        "goal.create": "Create a measurable personal goal.",
        "reminder.create": "Create a timezone-aware reminder.",
        "academy.course.create": "Create an editable Academy course outline.",
        "creator.draft.create": "Create an unpublished Creator Studio draft.",
    }
    return [{"name": name, "description": description, "permission": "read" if name in READ_TOOLS else "write", "available_to": [agent for agent, tools in TOOL_PERMISSIONS.items() if name in tools]} for name, description in descriptions.items()]


@router.post("/{agent_key}/tools/{tool_name:path}")
def invoke_tool(agent_key: str, tool_name: str, body: ToolInvocation, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if agent_key not in AGENTS:
        raise HTTPException(404, "Agent not found")
    if tool_name not in TOOL_PERMISSIONS.get(agent_key, set()):
        raise HTTPException(403, "This specialist is not permitted to invoke the requested tool")
    if len(body.arguments) > 20:
        raise HTTPException(422, "Tool argument count exceeds the limit")
    if tool_name not in READ_TOOLS and not body.confirm:
        raise HTTPException(409, "Explicit confirmation is required before invoking a write tool")
    try:
        result = _execute(db, tool_name, body.arguments)
        audit = Resource(resource_type="agent_tool_execution", title=f"{agent_key}: {tool_name}", status="completed", payload={"agent_key": agent_key, "tool": tool_name, "permission": "read" if tool_name in READ_TOOLS else "write", "result_id": result.get("id"), "executed_at": _now()})
        db.add(audit)
        db.commit()
        return {"agent": agent_key, "tool": tool_name, "status": "completed", "result": result, "audit_id": audit.id}
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc))
