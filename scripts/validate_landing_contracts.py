#!/usr/bin/env python3
"""Structural and cross-document validation for Living Intelligence v1 contracts.

This intentionally uses only the Python standard library so the repository CI
can validate contract artifacts without adding a runtime dependency.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "docs" / "landing"
SCHEMA_DIR = CONTRACTS / "contracts" / "schemas"
EXPECTED = {
    "approval.schema.json",
    "audit-event.schema.json",
    "capability.schema.json",
    "conversation.schema.json",
    "error-envelope.schema.json",
    "event.schema.json",
    "identity.schema.json",
    "model-request.schema.json",
    "policy-decision.schema.json",
    "retrieval-result.schema.json",
    "task-create-request.schema.json",
    "task.schema.json",
}


def fail(message: str) -> None:
    print(f"CONTRACT VALIDATION FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


def inspect_schema(node: object, path: str) -> None:
    if isinstance(node, list):
        for index, child in enumerate(node):
            inspect_schema(child, f"{path}[{index}]")
        return
    if not isinstance(node, dict):
        return
    ref = node.get("$ref")
    if ref is not None and (not isinstance(ref, str) or ref.startswith(("http://", "https://", "//"))):
        fail(f"{path}: remote/non-string $ref is prohibited")
    if "$ref" in node and not str(node["$ref"]).startswith("#"):
        fail(f"{path}: only local fragment references are permitted")
    props = node.get("properties")
    required = node.get("required")
    if props is not None and not isinstance(props, dict):
        fail(f"{path}: properties must be an object")
    if required is not None:
        if not isinstance(required, list) or not all(isinstance(item, str) for item in required):
            fail(f"{path}: required must be an array of strings")
        if not isinstance(props, dict):
            fail(f"{path}: required appears without properties")
        missing = sorted(set(required) - set(props))
        if missing:
            fail(f"{path}: required keys missing from properties: {missing}")
    if "additionalProperties" in node and not isinstance(node["additionalProperties"], (bool, dict)):
        fail(f"{path}: invalid additionalProperties value")
    for key, value in node.items():
        inspect_schema(value, f"{path}.{key}")


def main() -> None:
    if not SCHEMA_DIR.is_dir():
        fail(f"schema directory not found: {SCHEMA_DIR}")
    present = {path.name for path in SCHEMA_DIR.glob("*.json")}
    missing = sorted(EXPECTED - present)
    unexpected = sorted(present - EXPECTED)
    if missing or unexpected:
        fail(f"schema inventory mismatch; missing={missing}, unexpected={unexpected}")

    loaded: dict[str, dict] = {}
    for name in sorted(EXPECTED):
        path = SCHEMA_DIR / name
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            fail(f"{name}: invalid JSON ({exc})")
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            fail(f"{name}: must declare JSON Schema Draft 2020-12")
        if schema.get("type") != "object" or not isinstance(schema.get("properties"), dict):
            fail(f"{name}: top-level schema must be an object with properties")
        if not schema.get("title"):
            fail(f"{name}: missing schema title")
        inspect_schema(schema, name)
        loaded[name] = schema

    api = (CONTRACTS / "API_CONTRACTS.md").read_text(encoding="utf-8")
    task_statuses = loaded["task.schema.json"]["properties"]["status"]["enum"]
    for status in task_statuses:
        if f"`{status}`" not in api:
            fail(f"task status {status!r} is absent from API_CONTRACTS.md")
    event_types = loaded["event.schema.json"]["properties"]["type"]["enum"]
    for event_type in event_types:
        if f"`{event_type}`" not in api:
            fail(f"event type {event_type!r} is absent from API_CONTRACTS.md")

    required_docs = [
        "CAPABILITY_AND_POLICY_CONTRACTS.md",
        "MODEL_AND_RETRIEVAL_CONTRACTS.md",
        "IDENTITY_AND_AUDIT_CONTRACTS.md",
        "FRONTEND_STATE_MACHINE.md",
        "CONTRACT_DECISIONS.md",
        "CONTRACT_REVIEW.md",
    ]
    for name in required_docs:
        if not (CONTRACTS / name).is_file():
            fail(f"required contract document missing: {name}")

    print(f"Landing contracts OK: {len(loaded)} Draft 2020-12 schemas; task/event enums cross-checked; required docs present.")


if __name__ == "__main__":
    main()
