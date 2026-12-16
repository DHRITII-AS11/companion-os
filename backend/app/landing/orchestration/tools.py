"""Canonical tool-catalogue view and guarded execution pipeline for WS-03.

This module intentionally does not own a second executable registry. It projects
trusted metadata from the existing Companion capability catalogue and delegates
execution to LandingCapabilityService, which in turn delegates to the canonical
runtime. The injected metadata provider is a read-only adapter over that runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
import copy
import json
import re
import time

from app.landing.orchestration.capabilities import (
    CapabilityInvocation, LandingCapabilityService,
)
from app.landing.orchestration.store import canonical_digest

MAX_SCHEMA_DEPTH = 12
MAX_SCHEMA_NODES = 300
MAX_TOOL_SCHEMA_CHARS = 16_000
MAX_TOOL_RESULT_CHARS = 8_000
_ALLOWED_ENVIRONMENTS = {"in_process", "sandbox", "remote_mcp"}
_ALLOWED_RISK = {"A0", "A1", "A2", "A3", "A4"}
_TOOL_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,119}$")


@dataclass(frozen=True)
class ToolDescriptor:
    tool_id: str
    version: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    permission_requirements: tuple[str, ...]
    execution_environment: str
    timeout_seconds: int
    rate_limit_count: int
    rate_limit_window_seconds: int
    available: bool
    risk_classification: str
    module_owner: str = "platform"


class CanonicalToolMetadataProvider(Protocol):
    """Read-only metadata projection for a canonical registered capability."""
    def describe(self, capability: Any) -> ToolDescriptor | None: ...


class CanonicalToolCatalogue(Protocol):
    def resolve(self, capability_id: str, version: str) -> Any | None: ...
    def list_available(self, actor_id: str) -> list[Any]: ...


class ToolAccessPolicy(Protocol):
    def check_permissions(self, *, actor_id: str,
                          required_permissions: tuple[str, ...]) -> bool: ...


class ToolRateLimiter(Protocol):
    def allow(self, *, actor_id: str, tool_id: str,
              limit: int, window_seconds: int) -> bool: ...


class ToolAuditSink(Protocol):
    def ensure_available(self) -> None: ...
    def record(self, event: dict[str, Any]) -> None: ...


class ToolRegistry:
    """Actor-filtered facade over the canonical catalogue; stores no tool entries."""
    def __init__(self, *, catalogue: CanonicalToolCatalogue,
                 metadata: CanonicalToolMetadataProvider):
        self._catalogue = catalogue
        self._metadata = metadata

    @staticmethod
    def _validate_descriptor(item: ToolDescriptor) -> None:
        if (not isinstance(item.tool_id, str) or not _TOOL_ID.fullmatch(item.tool_id)
                or not isinstance(item.version, str)
                or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", item.version)
                or not isinstance(item.description, str) or not item.description.strip()
                or len(item.description) > 1000
                or not isinstance(item.input_schema, dict)
                or not isinstance(item.output_schema, dict)
                or not isinstance(item.permission_requirements, tuple)
                or len(item.permission_requirements) > 30
                or any(not isinstance(p, str) or not p or len(p) > 120 for p in item.permission_requirements)
                or item.execution_environment not in _ALLOWED_ENVIRONMENTS
                or isinstance(item.timeout_seconds, bool) or not isinstance(item.timeout_seconds, int)
                or not 1 <= item.timeout_seconds <= 120
                or isinstance(item.rate_limit_count, bool) or not isinstance(item.rate_limit_count, int)
                or not 1 <= item.rate_limit_count <= 10_000
                or isinstance(item.rate_limit_window_seconds, bool)
                or not isinstance(item.rate_limit_window_seconds, int)
                or not 1 <= item.rate_limit_window_seconds <= 86_400
                or not isinstance(item.available, bool)
                or item.risk_classification not in _ALLOWED_RISK
                or not isinstance(item.module_owner, str) or not item.module_owner
                or len(item.module_owner) > 80):
            raise ValueError("Canonical tool metadata is invalid")
        for schema in (item.input_schema, item.output_schema):
            _validate_schema_definition(schema)

    def list_available(self, actor_id: str) -> list[ToolDescriptor]:
        if not isinstance(actor_id, str) or not actor_id:
            raise PermissionError("A trusted actor is required")
        capabilities = self._catalogue.list_available(actor_id)
        if not isinstance(capabilities, list) or len(capabilities) > 200:
            raise ValueError("Canonical tool catalogue is invalid or oversized")
        projected: list[ToolDescriptor] = []
        seen: set[tuple[str, str]] = set()
        for capability in capabilities:
            descriptor = self._metadata.describe(capability)
            if descriptor is None:
                continue
            canonical_id = getattr(capability, "capability_id", None)
            canonical_version = getattr(capability, "capability_version", None)
            if canonical_id != descriptor.tool_id or canonical_version != descriptor.version:
                raise ValueError("Tool metadata does not match canonical capability identity")
            self._validate_descriptor(descriptor)
            descriptor = ToolDescriptor(
                tool_id=descriptor.tool_id, version=descriptor.version,
                description=descriptor.description,
                input_schema=copy.deepcopy(descriptor.input_schema),
                output_schema=copy.deepcopy(descriptor.output_schema),
                permission_requirements=tuple(descriptor.permission_requirements),
                execution_environment=descriptor.execution_environment,
                timeout_seconds=descriptor.timeout_seconds,
                rate_limit_count=descriptor.rate_limit_count,
                rate_limit_window_seconds=descriptor.rate_limit_window_seconds,
                available=descriptor.available,
                risk_classification=descriptor.risk_classification,
                module_owner=descriptor.module_owner,
            )
            key = (descriptor.tool_id, descriptor.version)
            if key in seen:
                raise ValueError("Canonical tool catalogue contains duplicate identities")
            seen.add(key)
            if descriptor.available:
                projected.append(descriptor)
        return projected

    def resolve(self, actor_id: str, tool_id: str, version: str) -> ToolDescriptor | None:
        return next((item for item in self.list_available(actor_id)
                     if item.tool_id == tool_id and item.version == version), None)


def _validate_schema_definition(schema: dict[str, Any]) -> None:
    nodes = 0
    def walk(node: Any, depth: int) -> None:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_SCHEMA_NODES or depth > MAX_SCHEMA_DEPTH:
            raise ValueError("Tool JSON schema exceeds structural limits")
        if not isinstance(node, dict):
            raise ValueError("Tool JSON schema nodes must be objects")
        allowed = {"type", "properties", "required", "additionalProperties", "items",
                   "enum", "minLength", "maxLength", "minimum", "maximum",
                   "minItems", "maxItems", "description"}
        if set(node) - allowed:
            raise ValueError("Tool JSON schema uses unsupported keywords")
        kind = node.get("type")
        if kind not in {"object", "array", "string", "integer", "number", "boolean", "null"}:
            raise ValueError("Tool JSON schema has an unsupported or missing type")
        if "properties" in node:
            if kind != "object" or not isinstance(node["properties"], dict) or len(node["properties"]) > 60:
                raise ValueError("Tool object schema properties are invalid")
            for key, child in node["properties"].items():
                if not isinstance(key, str) or not key or len(key) > 100:
                    raise ValueError("Tool schema property name is invalid")
                walk(child, depth + 1)
        if "required" in node:
            if (kind != "object" or not isinstance(node["required"], list)
                    or any(not isinstance(x, str) for x in node["required"])
                    or len(set(node["required"])) != len(node["required"])
                    or any(x not in node.get("properties", {}) for x in node["required"])):
                raise ValueError("Tool schema required list is invalid")
        if "additionalProperties" in node and (
            kind != "object" or not isinstance(node["additionalProperties"], bool)
        ):
            raise ValueError("Tool schema additionalProperties must be boolean")
        if kind == "array" and "items" not in node:
            raise ValueError("Tool array schema must declare items")
        if "items" in node:
            if kind != "array":
                raise ValueError("Tool schema items is only valid for arrays")
            walk(node["items"], depth + 1)
        for key in ("minLength", "maxLength", "minimum", "maximum", "minItems", "maxItems"):
            if key in node and (isinstance(node[key], bool) or not isinstance(node[key], (int, float))):
                raise ValueError("Tool schema bound is invalid")
        if "enum" in node and (not isinstance(node["enum"], list) or len(node["enum"]) > 100):
            raise ValueError("Tool schema enum is invalid")
    walk(schema, 0)
    try:
        encoded = json.dumps(schema, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Tool schema must be valid JSON") from exc
    if len(encoded) > MAX_TOOL_SCHEMA_CHARS:
        raise ValueError("Tool schema exceeds size limit")


def validate_json_schema(value: Any, schema: dict[str, Any], *, path: str = "$") -> None:
    """Small deterministic JSON-Schema subset; unsupported keywords fail at registration."""
    kind = schema["type"]
    valid = {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
        "null": value is None,
    }[kind]
    if not valid:
        raise ValueError(f"{path} must be {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path} is not an allowed value")
    if kind == "object":
        props = schema.get("properties", {})
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise ValueError(f"{path} is missing required properties")
        if schema.get("additionalProperties", True) is False and set(value) - props.keys():
            raise ValueError(f"{path} contains unknown properties")
        for key, item in value.items():
            if key in props:
                validate_json_schema(item, props[key], path=f"{path}.{key}")
    elif kind == "array":
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 10_000):
            raise ValueError(f"{path} item count is outside bounds")
        for index, item in enumerate(value):
            validate_json_schema(item, schema["items"], path=f"{path}[{index}]")
    elif kind == "string":
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 100_000):
            raise ValueError(f"{path} length is outside bounds")
    elif kind in {"integer", "number"}:
        if value < schema.get("minimum", float("-inf")) or value > schema.get("maximum", float("inf")):
            raise ValueError(f"{path} is outside numeric bounds")


class ToolAuditFailureAfterExecution(RuntimeError):
    """The canonical tool returned, but its mandatory audit append failed."""


class ToolExecutionPipeline:
    """Schema -> permission -> risk/approval -> canonical executor -> result -> audit."""
    def __init__(self, *, registry: ToolRegistry, access_policy: ToolAccessPolicy,
                 rate_limiter: ToolRateLimiter, capability_service: LandingCapabilityService,
                 audit: ToolAuditSink):
        self.registry = registry
        self.access_policy = access_policy
        self.rate_limiter = rate_limiter
        self.capability_service = capability_service
        self.audit = audit

    def execute(self, db: Any, *, actor_id: str, task_id: str, step_id: str,
                plan_revision: int, tool_id: str, version: str,
                arguments: dict[str, Any], target_effect_digest: str) -> dict[str, Any]:
        descriptor = self.registry.resolve(actor_id, tool_id, version)
        if descriptor is None or not descriptor.available:
            raise PermissionError("Tool is unknown or unavailable")
        validate_json_schema(arguments, descriptor.input_schema)
        try:
            encoded = json.dumps(arguments, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("Tool arguments must be valid JSON") from exc
        if len(encoded) > 8_000:
            raise ValueError("Tool arguments exceed execution limit")
        if self.access_policy.check_permissions(
            actor_id=actor_id, required_permissions=descriptor.permission_requirements,
        ) is not True:
            raise PermissionError("Tool permission requirements were not satisfied")
        if descriptor.risk_classification == "A4":
            raise PermissionError("A4 tools are never executable")
        if not self.rate_limiter.allow(
            actor_id=actor_id, tool_id=tool_id, limit=descriptor.rate_limit_count,
            window_seconds=descriptor.rate_limit_window_seconds,
        ):
            raise PermissionError("Tool rate limit exceeded")

        # Require an available audit sink before any side effect can begin.
        self.audit.ensure_available()
        started = time.monotonic()
        argument_digest = canonical_digest(arguments)
        try:
            result = self.capability_service.invoke(db, CapabilityInvocation(
                actor_id=actor_id, task_id=task_id, step_id=step_id,
                plan_revision=plan_revision, capability_id=tool_id,
                capability_version=version, arguments=arguments,
                target_effect_digest=target_effect_digest,
                expected_risk_tier=descriptor.risk_classification,
            ))
            validate_json_schema(result.result, descriptor.output_schema)
            status = result.status
            output = result.result
            effect_digest = result.effect_digest
        except Exception as exc:
            # Do not serialize exception text, arguments, or credentials into audit.
            self.audit.record({
                "event_type": "tool.execution", "actor_id": actor_id,
                "task_id": task_id, "step_id": step_id, "tool_id": tool_id,
                "tool_version": version, "argument_digest": argument_digest,
                "status": "failed_or_unknown", "error_type": type(exc).__name__,
                "duration_ms": int((time.monotonic() - started) * 1000),
            })
            raise
        try:
            self.audit.record({
                "event_type": "tool.execution", "actor_id": actor_id,
                "task_id": task_id, "step_id": step_id, "tool_id": tool_id,
                "tool_version": version, "argument_digest": argument_digest,
                "status": status, "effect_digest": effect_digest,
                "duration_ms": int((time.monotonic() - started) * 1000),
            })
        except Exception as exc:
            # The side effect may already have completed; callers must reconcile
            # using the canonical idempotency key and must not blindly retry.
            raise ToolAuditFailureAfterExecution(
                "Tool execution returned, but mandatory audit persistence failed"
            ) from exc
        return {"status": status, "result": output, "effect_digest": effect_digest}
