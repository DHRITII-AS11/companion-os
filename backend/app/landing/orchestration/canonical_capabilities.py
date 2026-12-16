"""Canonical, principal-scoped Landing capability registry.

Only bounded read-only A1 capabilities are registered in this first production
binding. Guest actors, write effects, external integrations and A2+ actions are
not registered. Adding a higher-risk capability requires a separate persistent,
plan-bound approval implementation and security review.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Any

from sqlalchemy import or_, select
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
        if item is None or os.getenv("LANDING_CAPABILITIES_ENABLED", "true").casefold() not in {"1", "true", "yes", "on"}:
            return None
        return item

    def list_available(self, actor_id: str) -> list[CapabilityDescriptor]:
        if not self._active_principal(actor_id):
            return []
        if os.getenv("LANDING_CAPABILITIES_ENABLED", "true").casefold() not in {"1", "true", "yes", "on"}:
            return []
        return [item.descriptor for item in self._entries]

    def public_catalogue(self, actor_id: str) -> list[dict[str, Any]]:
        if not self._active_principal(actor_id):
            return []
        if os.getenv("LANDING_CAPABILITIES_ENABLED", "true").casefold() not in {"1", "true", "yes", "on"}:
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
        enabled = os.getenv("LANDING_CAPABILITIES_ENABLED", "true").casefold() in {"1", "true", "yes", "on"}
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


class DenyUnimplementedPlanBoundApprovals(PlanBoundApprovalConsumer):
    """Fail-closed adapter until durable approval issuance/consumption is implemented.

    The current registry contains no A2/A3 capability, so this adapter cannot
    block any registered supported operation. It deliberately never accepts a
    caller-supplied approval or treats UI confirmation as authorization.
    """

    def consume_once(self, db: Any, *, actor_id: str, task_id: str, step_id: str,
                     plan_revision: int, capability_id: str, capability_version: str,
                     argument_digest: str, target_effect_digest: str) -> bool:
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
CANONICAL_CAPABILITY_APPROVALS = DenyUnimplementedPlanBoundApprovals()
CANONICAL_CAPABILITY_EXECUTOR = PrincipalReadOnlyCapabilityExecutor()
