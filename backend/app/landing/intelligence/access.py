"""Server-resolved actor classes and fail-closed Landing intelligence policy.

Guest identity issuance and registration are owned by Chat 06. This module consumes
only trusted server-side actor contexts; it never resolves identity from request data.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping, Literal

ActorKind = Literal[
    "anonymous_visitor", "guest_trial_user", "authenticated_user",
    "workspace_member", "administrator",
]


class ActorResolutionError(ValueError):
    """The supplied actor context is missing or not server-authenticated."""


class IntelligenceAccessDenied(PermissionError):
    """The actor's server-side policy does not permit the requested feature."""


@dataclass(frozen=True)
class ActorContext:
    kind: ActorKind
    actor_id: str | None
    principal_id: str | None = None
    workspace_id: str | None = None
    server_resolved: bool = True
    guest_session_id: str | None = None


@dataclass(frozen=True)
class IntelligenceLimits:
    model_access: bool
    requests_per_session: int
    input_tokens_per_request: int
    output_tokens_per_request: int
    conversation_messages: int
    memory_retention_days: int
    tools: bool
    agents: bool
    file_uploads: bool
    external_integrations: bool


# Guest trial remains disabled until Chat 06 supplies its signed, server-resolved
# guest actor/session contract and cross-workstream A0 tests pass.
GUEST_TRIAL_ENABLED = False

_POLICIES: dict[ActorKind, IntelligenceLimits] = {
    "anonymous_visitor": IntelligenceLimits(
        False, 0, 0, 0, 0, 0, False, False, False, False
    ),
    "guest_trial_user": IntelligenceLimits(
        False, 0, 0, 0, 10, 0, False, False, False, False
    ),
    "authenticated_user": IntelligenceLimits(
        True, 120, 40_000, 1_200, 500, 0, False, False, False, False
    ),
    "workspace_member": IntelligenceLimits(
        True, 120, 40_000, 1_200, 500, 0, False, False, False, False
    ),
    "administrator": IntelligenceLimits(
        True, 120, 40_000, 1_200, 500, 0, False, False, False, False
    ),
}


def actor_context_from_server(actor: Mapping[str, Any]) -> ActorContext:
    """Convert an auth dependency's trusted actor mapping into a typed context.

    The existing principal auth dependency proves an authenticated user through
    its signed token and active UserIdentity lookup. Elevated actor classes must
    additionally be explicitly marked server_resolved by the owning resolver.
    """
    if not isinstance(actor, Mapping):
        raise ActorResolutionError("A server-resolved actor is required")

    actor_kind = actor.get("actor_kind")
    if actor_kind is None:
        principal_id = actor.get("user_id")
        if (not isinstance(principal_id, str) or not principal_id
                or actor.get("legacy_local") is True):
            raise ActorResolutionError("A valid authenticated principal is required")
        return ActorContext(
            kind="authenticated_user", actor_id=principal_id,
            principal_id=principal_id, server_resolved=True,
        )

    if actor.get("server_resolved") is not True:
        raise ActorResolutionError("Actor kind must come from a trusted server resolver")
    if actor_kind not in _POLICIES:
        raise ActorResolutionError("Unknown actor kind")

    if actor_kind == "anonymous_visitor":
        visitor_id = actor.get("visitor_id")
        if not isinstance(visitor_id, str) or not visitor_id:
            raise ActorResolutionError("Anonymous visitor context is incomplete")
        return ActorContext("anonymous_visitor", visitor_id, server_resolved=True)

    if actor_kind == "guest_trial_user":
        guest_id = actor.get("guest_session_id")
        if not isinstance(guest_id, str) or not guest_id:
            raise ActorResolutionError("Guest trial session context is incomplete")
        return ActorContext("guest_trial_user", guest_id, server_resolved=True)

    principal_id = actor.get("principal_id", actor.get("user_id"))
    if not isinstance(principal_id, str) or not principal_id or actor.get("legacy_local") is True:
        raise ActorResolutionError("A valid authenticated principal is required")

    if actor_kind == "workspace_member":
        workspace_id = actor.get("workspace_id")
        if not isinstance(workspace_id, str) or not workspace_id:
            raise ActorResolutionError("Workspace membership context is incomplete")
        return ActorContext(
            "workspace_member", principal_id, principal_id, workspace_id, True
        )

    if actor_kind == "administrator":
        if actor.get("platform_admin") is not True:
            raise ActorResolutionError("Administrator status is not verified")
        return ActorContext(
            "administrator", principal_id, principal_id, server_resolved=True
        )

    if actor_kind == "authenticated_user":
        return ActorContext(
            "authenticated_user", principal_id, principal_id, server_resolved=True
        )

    raise ActorResolutionError("Unsupported actor kind")


def actor_context_from_guest_resolver(resolved: Mapping[str, Any]) -> ActorContext:
    """Adapt only Chat 06's trusted dependency result into a Landing guest actor.

    Call this with the return value of require_guest_access, never with request
    data. The stable guest ID and session row ID are kept distinct from principal
    identity and are suitable for worker revalidation without storing a bearer token.
    """
    if not isinstance(resolved, Mapping):
        raise ActorResolutionError("A trusted guest resolver result is required")
    guest_id = resolved.get("guest_id")
    session_id = resolved.get("session_id")
    if not isinstance(guest_id, str) or not guest_id:
        raise ActorResolutionError("Trusted guest resolver result has no guest identity")
    if not isinstance(session_id, str) or not session_id:
        raise ActorResolutionError("Trusted guest resolver result has no session binding")
    actor = actor_context_from_server({
        "actor_kind": "guest_trial_user",
        "guest_session_id": guest_id,
        "server_resolved": True,
    })
    return ActorContext(
        kind=actor.kind,
        actor_id=actor.actor_id,
        principal_id=None,
        workspace_id=None,
        server_resolved=True,
        guest_session_id=session_id,
    )


def intelligence_limits(actor: ActorContext) -> IntelligenceLimits:
    if not isinstance(actor, ActorContext) or not actor.server_resolved:
        raise ActorResolutionError("A server-resolved actor is required")
    return _POLICIES[actor.kind]


def require_intelligence_feature(actor: ActorContext, feature: str) -> None:
    """Enforce feature access independently of UI visibility or model suggestions."""
    limits = intelligence_limits(actor)
    if actor.kind == "guest_trial_user" and not GUEST_TRIAL_ENABLED:
        raise IntelligenceAccessDenied("Guest trial is not enabled for this deployment")

    allowed = {
        "model": limits.model_access,
        "tools": limits.tools,
        "agents": limits.agents,
        "file_uploads": limits.file_uploads,
        "external_integrations": limits.external_integrations,
    }.get(feature)
    if allowed is not True:
        raise IntelligenceAccessDenied(f"Actor is not permitted to use {feature}")


@dataclass(frozen=True)
class GuestTransitionPlan:
    """A transfer manifest, never a permission or credential transfer."""

    source_guest_session_id: str
    destination_principal_id: str
    eligible_conversation_ids: tuple[str, ...]
    permission_context: Literal["authenticated_user"] = "authenticated_user"


def plan_guest_to_user_transition(
    *,
    guest_session_id: str,
    principal_id: str,
    eligible_conversation_ids: list[str],
    explicitly_consented: bool,
    temporary_data_ids: set[str] | None = None,
    sensitive_data_ids: set[str] | None = None,
) -> GuestTransitionPlan:
    """Build a minimal transfer manifest from server-vetted IDs after consent.

    This function does not move data. Chat 06 owns identity linking and the
    transactional resource transfer. Guest permissions are never included.
    """
    if explicitly_consented is not True:
        raise IntelligenceAccessDenied("Explicit consent is required for guest transfer")
    if (not isinstance(guest_session_id, str) or not guest_session_id
            or not isinstance(principal_id, str) or not principal_id
            or guest_session_id == principal_id):
        raise ActorResolutionError("Guest and authenticated identities are invalid")

    temporary = temporary_data_ids or set()
    sensitive = sensitive_data_ids or set()
    selected: list[str] = []
    seen: set[str] = set()
    for item in eligible_conversation_ids:
        if not isinstance(item, str) or not item or len(item) > 128:
            continue
        if item in seen or item in temporary or item in sensitive:
            continue
        seen.add(item)
        selected.append(item)
        if len(selected) == 20:
            break
    return GuestTransitionPlan(
        source_guest_session_id=guest_session_id,
        destination_principal_id=principal_id,
        eligible_conversation_ids=tuple(selected),
    )
