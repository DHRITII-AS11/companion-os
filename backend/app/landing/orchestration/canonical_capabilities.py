"""Canonical, principal-scoped Landing capability registry.

Only bounded read-only A1 capabilities are registered in this first production
binding. Guest actors, write effects, external integrations and A2+ actions are
not registered. Adding a higher-risk capability requires a separate persistent,
plan-bound approval implementation and security review.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import os
import re
import uuid
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.db import SessionLocal, SHARED_RESOURCE_TYPES
from app.models import Memory, Resource, UserIdentity
from app.landing.orchestration.capabilities import (
    CapabilityDescriptor,
    CapabilityExecutionResult,
    CapabilityPolicyDecision,
    CanonicalCapabilityExecutor,
    CanonicalCapabilityRegistry,
    LandingCapabilityPolicy,
    PlanBoundApprovalConsumer,
)
from app.landing.orchestration.store import canonical_digest


@dataclass(frozen=True)
class RegisteredCapability:
    descriptor: CapabilityDescriptor
    permission: str
    handler: str
    category: str
    description: str


def _terms(query: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9+#.-]{2,}", query.casefold())[:8]


class PrincipalCapabilityRegistry(CanonicalCapabilityRegistry):
    """Single canonical descriptor catalogue used by Landing planning and discovery."""

    _entries = (
        RegisteredCapability(
            CapabilityDescriptor("resource.search", "1.0.0", "Search workspace resources", "A1",
                                  "Search your own resources and explicitly shared platform catalogue items."),
            "landing.resources.read", "resource.search", "research",
            "Searches only the active principal's resources plus approved shared catalogue records.",
        ),
        RegisteredCapability(
            CapabilityDescriptor("memory.search", "1.0.0", "Search personal memory", "A1",
                                  "Find matching records in your own private memory."),
            "landing.memory.read", "memory.search", "productivity",
            "Searches memory records owned by the authenticated principal only.",
        ),
    )

    def __init__(self, session_factory=SessionLocal):
        self._session_factory = session_factory
        self._by_key = {(item.descriptor.capability_id, item.descriptor.capability_version): item
                        for item in self._entries}

    def _active_principal(self, actor_id: str) -> bool:
        if not isinstance(actor_id, str) or not actor_id or len(actor_id) > 64:
            return False
        with self._session_factory() as db:
            return db.scalar(select(UserIdentity.id).where(
                UserIdentity.id == actor_id, UserIdentity.is_active.is_(True)
            )) is not None

    def resolve(self, capability_id: str, version: str) -> RegisteredCapability | None:
        item = self._by_key.get((capability_id, version))
        if item is None or os.getenv("LANDING_CAPABILITIES_ENABLED", "false").casefold() not in {"1", "true", "yes", "on"}:
            return None
        return item

    def list_available(self, actor_id: str) -> list[CapabilityDescriptor]:
        if not self._active_principal(actor_id):
            return []
        if os.getenv("LANDING_CAPABILITIES_ENABLED", "false").casefold() not in {"1", "true", "yes", "on"}:
            return []
        return [item.descriptor for item in self._entries]

    def public_catalogue(self, actor_id: str) -> list[dict[str, Any]]:
        if not self._active_principal(actor_id):
            return []
        if os.getenv("LANDING_CAPABILITIES_ENABLED", "false").casefold() not in {"1", "true", "yes", "on"}:
            return []
        return [{
            "id": item.descriptor.capability_id,
            "version": item.descriptor.capability_version,
            "name": item.descriptor.label,
            "description": item.description,
            "category": item.category,
            "risk_tier": item.descriptor.risk_tier,
            "guest_allowed": False,
            "requires_confirmation": False,
            "availability": "available",
        } for item in self._entries]


class PrincipalReadOnlyCapabilityPolicy(LandingCapabilityPolicy):
    """Backend policy: active principal + registered permission + strict argument shape."""

    def __init__(self, session_factory=SessionLocal):
        self._session_factory = session_factory

    def evaluate(self, *, actor_id: str, capability: RegisteredCapability,
                 arguments: dict[str, Any]) -> CapabilityPolicyDecision:
        active = False
        with self._session_factory() as db:
            active = db.scalar(select(UserIdentity.id).where(
                UserIdentity.id == actor_id, UserIdentity.is_active.is_(True)
            )) is not None
        descriptor = capability.descriptor
        valid_args = (
            isinstance(arguments, dict)
            and set(arguments).issubset({"query"})
            and isinstance(arguments.get("query"), str)
            and 1 <= len(arguments["query"].strip()) <= 500
        )
        enabled = os.getenv("LANDING_CAPABILITIES_ENABLED", "false").casefold() in {"1", "true", "yes", "on"}
        allowed = active and enabled and valid_args and descriptor.risk_tier == "A1"
        return CapabilityPolicyDecision(
            allowed=allowed,
            capability_id=descriptor.capability_id,
            capability_version=descriptor.capability_version,
            risk_tier=descriptor.risk_tier,
            permission=capability.permission,
            feature_enabled=enabled,
            step_up_verified=False,
            reason=None if allowed else "Principal, feature gate, risk tier or arguments failed policy.",
        )


def issue_plan_bound_approval(db: Session, *, actor_id: str, task_id: str, step_id: str,
                             plan_revision: int, capability_id: str, capability_version: str,
                             argument_digest: str, target_effect_digest: str,
                             approved_by: str) -> str:
    """Persist an approval only after the trusted approval route verifies human intent.

    This function is deliberately not exposed as a public route by this increment.
    Callers must establish ownership, plan revision and explicit confirmation first.
    """
    if db.info.get("principal_id") != actor_id or approved_by != actor_id:
        raise PermissionError("Approval issuer must be the active task principal")
    if (not task_id or not step_id or isinstance(plan_revision, bool)
            or not isinstance(plan_revision, int) or plan_revision < 1
            or not capability_id or not capability_version
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", argument_digest)
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", target_effect_digest)):
        raise ValueError("Plan-bound approval binding is invalid")
    approval_id = str(uuid.uuid4())
    db.add(Resource(
        owner_id=actor_id,
        resource_type="landing_capability_approval",
        title=f"Approval for {capability_id}",
        status="approved",
        payload={
            "approval_id": approval_id, "task_id": task_id, "step_id": step_id,
            "plan_revision": plan_revision, "capability_id": capability_id,
            "capability_version": capability_version, "argument_digest": argument_digest,
            "target_effect_digest": target_effect_digest, "approved_by": approved_by,
            "approved_at": datetime.now(timezone.utc).isoformat(),
        },
    ))
    db.flush()
    return approval_id


class DatabasePlanBoundApprovalConsumer(PlanBoundApprovalConsumer):
    """Atomically consume an owner-scoped, one-time approval in the caller transaction."""

    def consume_once(self, db: Any, *, actor_id: str, task_id: str, step_id: str,
                     plan_revision: int, capability_id: str, capability_version: str,
                     argument_digest: str, target_effect_digest: str) -> bool:
        if db.info.get("principal_id") != actor_id:
            return False
        rows = db.scalars(select(Resource).where(
            Resource.owner_id == actor_id,
            Resource.resource_type == "landing_capability_approval",
            Resource.status == "approved",
        ).order_by(Resource.created_at.asc()).with_for_update()).all()
        for row in rows:
            payload = row.payload if isinstance(row.payload, dict) else {}
            expected = {
                "task_id": task_id, "step_id": step_id, "plan_revision": plan_revision,
                "capability_id": capability_id, "capability_version": capability_version,
                "argument_digest": argument_digest,
                "target_effect_digest": target_effect_digest,
                "approved_by": actor_id,
            }
            if any(payload.get(key) != value for key, value in expected.items()):
                continue
            consumed_payload = dict(payload)
            consumed_payload["consumed_at"] = datetime.now(timezone.utc).isoformat()
            changed = db.execute(update(Resource).where(
                Resource.id == row.id,
                Resource.owner_id == actor_id,
                Resource.resource_type == "landing_capability_approval",
                Resource.status == "approved",
            ).values(status="consumed", payload=consumed_payload,
                     updated_at=datetime.now(timezone.utc)).execution_options(synchronize_session=False))
            if changed.rowcount == 1:
                db.flush()
                return True
        return False


class PrincipalReadOnlyCapabilityExecutor(CanonicalCapabilityExecutor):
    """Execute the registered read-only handlers with explicit tenant predicates."""

    def invoke(self, db: Session, *, actor_id: str, capability: RegisteredCapability,
               arguments: dict[str, Any], idempotency_key: str) -> CapabilityExecutionResult:
        if db.info.get("principal_id") != actor_id:
            raise PermissionError("Database principal context does not match capability actor")
        query = arguments.get("query")
        if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
            raise ValueError("A bounded non-empty query is required")
        terms = _terms(query)
        if not terms:
            result: dict[str, Any] = {"items": []}
        elif capability.handler == "resource.search":
            shared = (Resource.owner_id.is_(None) & Resource.resource_type.in_(SHARED_RESOURCE_TYPES))
            rows = db.scalars(
                select(Resource).where(
                    or_(Resource.owner_id == actor_id, shared),
                    or_(*[Resource.title.ilike(f"%{term}%") for term in terms]),
                ).order_by(Resource.updated_at.desc()).limit(12)
            ).all()
            result = {"items": [
                {"id": row.id, "type": row.resource_type, "title": row.title, "status": row.status}
                for row in rows
            ]}
        elif capability.handler == "memory.search":
            rows = db.scalars(
                select(Memory).where(
                    Memory.owner_id == actor_id,
                    or_(*[Memory.content.ilike(f"%{term}%") for term in terms]),
                ).order_by(Memory.importance.desc()).limit(8)
            ).all()
            result = {"items": [
                {"id": row.id, "category": row.category, "content": row.content[:600],
                 "importance": row.importance}
                for row in rows
            ]}
        else:
            raise PermissionError("Capability handler is not registered")
        return CapabilityExecutionResult(
            status="succeeded", result=result, effect_digest=canonical_digest(result)
        )


CANONICAL_CAPABILITY_REGISTRY = PrincipalCapabilityRegistry()
CANONICAL_CAPABILITY_POLICY = PrincipalReadOnlyCapabilityPolicy()
CANONICAL_CAPABILITY_APPROVALS = DatabasePlanBoundApprovalConsumer()
CANONICAL_CAPABILITY_EXECUTOR = PrincipalReadOnlyCapabilityExecutor()
