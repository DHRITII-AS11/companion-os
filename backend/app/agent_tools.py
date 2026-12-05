"""Read-only, capability-allowlisted local tools for specialist agents."""
from __future__ import annotations
import re
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.models import Resource, Memory, Workflow
from app.analytics import growth_insights

AGENT_TOOL_ALLOWLIST = {
    "research": {"resource.search", "memory.search", "analytics.growth"},
    "tutor": {"academy.paths", "resource.search", "memory.search"},
    "problem_solver": {"resource.search", "memory.search"},
    "engineer": {"resource.search", "analytics.growth"},
    "debugger": {"resource.search", "memory.search"},
    "career": {"resource.search", "analytics.growth"},
    "creator": {"resource.search"},
    "reviewer": {"resource.search", "analytics.growth"},
}


def _resource_search(db: Session, query: str) -> list[dict]:
    terms = [term for term in re.findall(r"[A-Za-z0-9+#.-]{3,}", query.lower())[:5]]
    if not terms: return []
    rows = db.scalars(select(Resource).where(or_(*[Resource.title.ilike(f"%{term}%") for term in terms])).order_by(Resource.updated_at.desc()).limit(8)).all()
    return [{"id": row.id, "type": row.resource_type, "title": row.title, "status": row.status} for row in rows]


def _memory_search(db: Session, query: str) -> list[dict]:
    terms = [term for term in re.findall(r"[A-Za-z0-9+#.-]{3,}", query.lower())[:5]]
    if not terms: return []
    rows = db.scalars(select(Memory).where(or_(*[Memory.content.ilike(f"%{term}%") for term in terms])).order_by(Memory.importance.desc()).limit(5)).all()
    return [{"id": row.id, "category": row.category, "content": row.content[:600], "importance": row.importance} for row in rows]


def invoke_agent_tools(db: Session | None, agent_key: str, objective: str) -> list[dict]:
    if db is None: return []
    calls = {
        "research": ["resource.search", "memory.search", "analytics.growth"],
        "tutor": ["academy.paths", "resource.search", "memory.search"],
        "problem_solver": ["resource.search"],
        "engineer": ["resource.search", "analytics.growth"],
        "debugger": ["resource.search", "memory.search"],
        "career": ["resource.search", "analytics.growth"],
        "creator": ["resource.search"],
        "reviewer": ["resource.search"],
    }.get(agent_key, [])
    results = []
    for name in calls:
        if name not in AGENT_TOOL_ALLOWLIST.get(agent_key, set()):
            results.append({"tool": name, "status": "denied", "result": None}); continue
        if name == "resource.search": result = _resource_search(db, objective)
        elif name == "memory.search": result = _memory_search(db, objective)
        elif name == "analytics.growth": result = growth_insights(db)
        elif name == "academy.paths":
            paths = db.scalars(select(Resource).where(Resource.resource_type == "learning_path").order_by(Resource.id)).all()
            result = [{"id": row.id, "title": row.title, "description": row.payload.get("description"), "skills": len(row.payload.get("node_ids", []))} for row in paths]
        else: result = None
        results.append({"tool": name, "status": "completed", "result": result})
    return results
