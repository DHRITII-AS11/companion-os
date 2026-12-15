#!/usr/bin/env python3
"""Validate immutable, complete evidence for the 12 landing acceptance journeys."""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

JOURNEYS = tuple(f"AG-{number:02d}" for number in range(1, 13))
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


def validate_manifest(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest must be a JSON object"]
    for field in ("repository", "branch", "environment"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            errors.append(f"{field} must be a non-empty string")
    if not isinstance(data.get("commit_sha"), str) or not SHA_RE.fullmatch(data["commit_sha"]):
        errors.append("commit_sha must be an exact 40-character lowercase SHA")
    if not isinstance(data.get("workflow_run_id"), int) or isinstance(data.get("workflow_run_id"), bool) or data["workflow_run_id"] <= 0:
        errors.append("workflow_run_id must be a positive integer")
    journeys = data.get("journeys")
    if not isinstance(journeys, list):
        return errors + ["journeys must be an array"]
    by_id: dict[str, dict] = {}
    for index, item in enumerate(journeys):
        if not isinstance(item, dict):
            errors.append(f"journeys[{index}] must be an object")
            continue
        journey_id = item.get("id")
        if journey_id not in JOURNEYS:
            errors.append(f"journeys[{index}] has an unknown journey id")
            continue
        if journey_id in by_id:
            errors.append(f"duplicate journey: {journey_id}")
            continue
        by_id[journey_id] = item
    for journey_id in JOURNEYS:
        item = by_id.get(journey_id)
        if item is None:
            errors.append(f"missing journey: {journey_id}")
            continue
        if item.get("status") != "passed":
            errors.append(f"{journey_id} is not passed")
        if not isinstance(item.get("command"), str) or not item["command"].strip():
            errors.append(f"{journey_id} is missing its test command")
        for count in ("tests_passed", "tests_failed", "tests_skipped"):
            value = item.get(count)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                errors.append(f"{journey_id}.{count} must be a non-negative integer")
        if all(isinstance(item.get(k), int) and not isinstance(item.get(k), bool) for k in ("tests_passed", "tests_failed", "tests_skipped")):
            if item["tests_passed"] < 1 or item["tests_failed"] != 0 or item["tests_skipped"] != 0:
                errors.append(f"{journey_id} must have >=1 pass and zero failures/skips")
        artifacts = item.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts or not all(isinstance(x, str) and x.strip() for x in artifacts):
            errors.append(f"{journey_id} must reference at least one evidence artifact")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ACCEPTANCE GATE: cannot read manifest: {exc}", file=sys.stderr)
        return 2
    errors = validate_manifest(data)
    if errors:
        for error in errors:
            print(f"ACCEPTANCE GATE: {error}", file=sys.stderr)
        return 1
    print("Acceptance evidence manifest is structurally complete; this does not grant formal acceptance.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
