"""WS-07 contract fixture conformance against the pinned Landing v1.0.0 schemas.

This deliberately validates only the JSON Schema keywords used by the pinned
contract files. The repository's canonical validator remains authoritative for
schema inventory and cross-document checks; this is not a general JSON Schema
implementation and must fail closed on an unsupported assertion keyword.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "docs" / "landing" / "contracts" / "schemas"
API_CONTRACT = ROOT / "docs" / "landing" / "API_CONTRACTS.md"
POLICY_CONTRACT = ROOT / "docs" / "landing" / "CAPABILITY_AND_POLICY_CONTRACTS.md"
IDENTITY_CONTRACT = ROOT / "docs" / "landing" / "IDENTITY_AND_AUDIT_CONTRACTS.md"

SCHEMA_NAMES = {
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

ASSERTION_KEYWORDS = {
    "type", "enum", "const", "required", "properties", "additionalProperties",
    "items", "minLength", "maxLength", "minimum", "maximum", "maxItems",
    "maxProperties", "uniqueItems", "pattern", "format", "allOf", "if",
    "then", "not",
}
ANNOTATION_KEYWORDS = {"$schema", "$id", "title", "description", "default"}


def _load_schemas() -> dict[str, dict[str, Any]]:
    assert SCHEMA_DIR.is_dir(), f"Missing contract schema directory: {SCHEMA_DIR}"
    actual = {path.name for path in SCHEMA_DIR.glob("*.json")}
    assert actual == SCHEMA_NAMES, (
        f"Schema inventory mismatch: missing={sorted(SCHEMA_NAMES - actual)}, "
        f"unexpected={sorted(actual - SCHEMA_NAMES)}"
    )
    return {
        name: json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
        for name in sorted(SCHEMA_NAMES)
    }


def _assert_supported_keywords(schema: Any, path: str = "$") -> None:
    if not isinstance(schema, dict):
        return
    unsupported = set(schema) - ASSERTION_KEYWORDS - ANNOTATION_KEYWORDS
    assert not unsupported, f"{path}: unsupported schema keywords: {sorted(unsupported)}"
    for key, child in schema.get("properties", {}).items():
        _assert_supported_keywords(child, f"{path}.properties.{key}")
    if isinstance(schema.get("items"), dict):
        _assert_supported_keywords(schema["items"], f"{path}.items")
    if isinstance(schema.get("additionalProperties"), dict):
        _assert_supported_keywords(schema["additionalProperties"], f"{path}.additionalProperties")
    for index, child in enumerate(schema.get("allOf", [])):
        _assert_supported_keywords(child, f"{path}.allOf[{index}]")
    for keyword in ("if", "then", "not"):
        if isinstance(schema.get(keyword), dict):
            _assert_supported_keywords(schema[keyword], f"{path}.{keyword}")


def _matches(instance: Any, schema: dict[str, Any]) -> bool:
    errors: list[str] = []
    _validate(instance, schema, "$", errors)
    return not errors


def _validate(instance: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type is not None:
        choices = expected_type if isinstance(expected_type, list) else [expected_type]
        def type_ok(kind: str) -> bool:
            return {
                "object": lambda: isinstance(instance, dict),
                "array": lambda: isinstance(instance, list),
                "string": lambda: isinstance(instance, str),
                "integer": lambda: isinstance(instance, int) and not isinstance(instance, bool),
                "number": lambda: isinstance(instance, (int, float)) and not isinstance(instance, bool),
                "boolean": lambda: isinstance(instance, bool),
                "null": lambda: instance is None,
            }[kind]()
        if not any(type_ok(kind) for kind in choices):
            errors.append(f"{path}: expected type {choices}")
            return

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value is not in enum")
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: value does not match const")

    if isinstance(instance, str):
        if len(instance) < schema.get("minLength", 0):
            errors.append(f"{path}: below minLength")
        if len(instance) > schema.get("maxLength", float("inf")):
            errors.append(f"{path}: exceeds maxLength")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(f"{path}: pattern mismatch ({schema['pattern']})")
        if schema.get("format") == "uuid":
            try:
                uuid.UUID(instance)
            except (ValueError, AttributeError):
                errors.append(f"{path}: invalid UUID")
        if schema.get("format") == "date-time":
            try:
                datetime.fromisoformat(instance.replace("Z", "+00:00"))
            except ValueError:
                errors.append(f"{path}: invalid date-time")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema.get("minimum", float("-inf")):
            errors.append(f"{path}: below minimum")
        if instance > schema.get("maximum", float("inf")):
            errors.append(f"{path}: exceeds maximum")

    if isinstance(instance, list):
        if len(instance) > schema.get("maxItems", float("inf")):
            errors.append(f"{path}: exceeds maxItems")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in instance}) != len(instance):
            errors.append(f"{path}: duplicate array item")
        if "items" in schema:
            for index, value in enumerate(instance):
                _validate(value, schema["items"], f"{path}[{index}]", errors)

    if isinstance(instance, dict):
        if len(instance) > schema.get("maxProperties", float("inf")):
            errors.append(f"{path}: exceeds maxProperties")
        required = schema.get("required", [])
        for key in required:
            if key not in instance:
                errors.append(f"{path}.{key}: required property missing")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extras = set(instance) - set(properties)
            if extras:
                errors.append(f"{path}: unexpected properties {sorted(extras)}")
        for key, value in instance.items():
            if key in properties:
                _validate(value, properties[key], f"{path}.{key}", errors)

    for index, child in enumerate(schema.get("allOf", [])):
        _validate(instance, child, f"{path}.allOf[{index}]", errors)
    if "if" in schema and "then" in schema and _matches(instance, schema["if"]):
        _validate(instance, schema["then"], f"{path}.then", errors)
    if "not" in schema and _matches(instance, schema["not"]):
        errors.append(f"{path}: prohibited by not")


def _example(schema: dict[str, Any], field: str = "") -> Any:
    if "const" in schema:
        return schema["const"]
    if "enum" in schema:
        return schema["enum"][0]
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((item for item in kind if item != "null"), kind[0])
    if kind == "object" or ("properties" in schema and kind is None):
        result = {
            key: _example(schema["properties"][key], key)
            for key in schema.get("required", [])
        }
        for condition in schema.get("allOf", []):
            if "if" in condition and "then" in condition and _matches(result, condition["if"]):
                for key in condition["then"].get("required", []):
                    if key not in result:
                        property_schema = schema.get("properties", {}).get(key, {})
                        result[key] = _example(property_schema, key)
        return result
    if kind == "array":
        return []
    if kind == "string":
        if schema.get("format") == "uuid":
            return "12345678-1234-4234-8234-123456789abc"
        if schema.get("format") == "date-time":
            return "2026-12-15T00:00:00Z"
        pattern = schema.get("pattern", "")
        if "sha256:" in pattern:
            return "sha256:" + "a" * 64
        if "0-9" in pattern:
            return "1.0.0"
        return "x" * max(1, schema.get("minLength", 1))
    if kind == "integer":
        return schema.get("minimum", 1)
    if kind == "number":
        return schema.get("minimum", 0)
    if kind == "boolean":
        return False
    if kind == "null":
        return None
    return {}


@pytest.fixture(scope="module")
def schemas() -> dict[str, dict[str, Any]]:
    return _load_schemas()


def test_all_pinned_schemas_are_draft_2020_12_object_contracts(schemas):
    for name, schema in schemas.items():
        assert schema.get("$schema") == "https://json-schema.org/draft/2020-12/schema", name
        assert schema.get("type") == "object", name
        assert isinstance(schema.get("properties"), dict), name
        assert schema.get("additionalProperties") is False, name
        assert set(schema.get("required", [])) <= set(schema["properties"]), name
        _assert_supported_keywords(schema, name)


@pytest.mark.parametrize("name", sorted(SCHEMA_NAMES))
def test_minimal_required_fixture_conforms_to_schema(name, schemas):
    schema = schemas[name]
    fixture = _example(schema)
    errors: list[str] = []
    _validate(fixture, schema, name, errors)
    assert not errors, f"{name} generated fixture failed: {errors}"


@pytest.mark.parametrize("name", sorted(SCHEMA_NAMES))
def test_required_field_omission_is_rejected(name, schemas):
    schema = schemas[name]
    required = schema.get("required", [])
    assert required, f"{name} unexpectedly has no required fields"
    fixture = _example(schema)
    fixture.pop(required[0], None)
    errors: list[str] = []
    _validate(fixture, schema, name, errors)
    assert errors, f"{name} accepted fixture missing required field {required[0]}"


@pytest.mark.parametrize("name", sorted(SCHEMA_NAMES))
def test_unknown_top_level_property_is_rejected(name, schemas):
    fixture = _example(schemas[name])
    fixture["__ws07_untrusted_extra"] = True
    errors: list[str] = []
    _validate(fixture, schemas[name], name, errors)
    assert any("unexpected properties" in error for error in errors), name


def test_identity_contract_enforces_principal_guest_separation(schemas):
    schema = schemas["identity.schema.json"]
    principal = _example(schema)
    principal["access_tier"] = "authenticated"
    assert principal["kind"] == "principal"
    assert "principal_id" in principal
    assert "guest_session_id" not in principal
    assert _matches(principal, schema)
    guest = {"kind": "guest", "access_tier": "guest", "guest_session_id": "12345678-1234-4234-8234-123456789abc"}
    assert _matches(guest, schema)
    forged_guest = {**guest, "principal_id": "principal-1"}
    assert not _matches(forged_guest, schema)


def test_task_request_does_not_accept_client_authority_fields(schemas):
    props = set(schemas["task-create-request.schema.json"]["properties"])
    assert not props.intersection({
        "actor", "owner_id", "principal_id", "role", "access_tier",
        "permissions", "policy_decision", "capability_id",
    })


def test_approval_contract_requires_plan_and_argument_binding(schemas):
    required = set(schemas["approval.schema.json"]["required"])
    assert {
        "task_id", "step_id", "plan_revision", "capability_id",
        "capability_version", "argument_digest", "target_digest", "expires_at",
    } <= required


def test_event_contract_has_monotonic_sequence_and_version(schemas):
    props = schemas["event.schema.json"]["properties"]
    assert props["sequence"]["type"] == "integer"
    assert props["sequence"]["minimum"] == 1
    assert props["event_version"]["const"] == 1
    assert len(props["type"]["enum"]) >= 10


def test_policy_contract_is_fail_closed_and_guest_is_restricted():
    policy = POLICY_CONTRACT.read_text(encoding="utf-8")
    identity = IDENTITY_CONTRACT.read_text(encoding="utf-8")
    assert "fail closed" in policy.lower()
    assert "A4" in policy and "Deny" in policy
    assert "public A0" in identity
    assert "no private memory" in identity


def test_api_contract_requires_idempotency_and_safe_timeout_reconciliation():
    api = API_CONTRACT.read_text(encoding="utf-8")
    assert "Idempotency-Key" in api
    assert "same key + different body returns 409" in api
    assert "snapshot/reconciliation before resubmission" in api.lower()
    assert "never accept the master provisioning credential" in api.lower()


def test_canonical_repository_contract_validator_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_landing_contracts.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _schema_at(schema: dict[str, Any], path: tuple[str, ...]) -> dict[str, Any]:
    current: Any = schema
    for key in path:
        current = current[key]
    return current


@pytest.mark.parametrize(
    ("schema_name", "property_path"),
    [
        ("approval.schema.json", ("properties", "capability_version")),
        ("capability.schema.json", ("properties", "version")),
        ("task.schema.json", ("properties", "plan", "properties", "steps", "items", "properties", "capability_version")),
    ],
)
def test_semver_pattern_accepts_standard_semver(schema_name, property_path, schemas):
    pattern = _schema_at(schemas[schema_name], property_path)["pattern"]
    assert re.search(pattern, "1.0.0"), (
        f"{schema_name}.{'.'.join(property_path)} rejects valid semantic version 1.0.0; "
        f"pattern is {pattern!r}. Correct the source contract in Chat 00's "
        "Phase 2 contract branch, then update the pinned schema SHA."
    )
