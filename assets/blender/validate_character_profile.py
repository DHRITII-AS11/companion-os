#!/usr/bin/env python3
"""Validate the editable Phase 2 character identity profile."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
REQUIRED = ("profile_id", "style", "presentation", "face_shape", "skin_tone", "hair", "eyes", "outfit", "palette", "proportions")


def validate(profile: dict) -> list[str]:
    errors: list[str] = []
    missing = [key for key in REQUIRED if key not in profile]
    if missing:
        errors.append("missing required fields: " + ", ".join(missing))
    for key in ("profile_id", "style", "presentation", "face_shape", "hair", "eyes", "outfit"):
        if key in profile and (not isinstance(profile[key], str) or not profile[key].strip()):
            errors.append(f"{key} must be a non-empty string")
    for key in ("skin_tone",):
        if key in profile and (not isinstance(profile[key], str) or not HEX.fullmatch(profile[key])):
            errors.append(f"{key} must be a six-digit hex color")
    palette = profile.get("palette")
    if not isinstance(palette, list) or len(palette) < 2 or any(not isinstance(color, str) or not HEX.fullmatch(color) for color in palette):
        errors.append("palette must contain at least two six-digit hex colors")
    proportions = profile.get("proportions")
    if not isinstance(proportions, dict):
        errors.append("proportions must be an object")
    else:
        for key, low, high in (("shoulder_width", 0.36, 0.58), ("waist_width", 0.24, 0.40)):
            value = proportions.get(key)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not low <= value <= high:
                errors.append(f"proportions.{key} must be between {low} and {high}")
    if profile.get("identity_locked") is not False:
        errors.append("Phase 2 profile must remain identity_locked=false until final approval")
    return errors


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: validate_character_profile.py PROFILE.json", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"character profile invalid: {exc}", file=sys.stderr)
        return 1
    if not isinstance(profile, dict):
        print("character profile must be a JSON object", file=sys.stderr)
        return 1
    errors = validate(profile)
    if errors:
        for error in errors:
            print("ERROR: " + error, file=sys.stderr)
        return 1
    print(json.dumps({"result": "PASS", "profile_id": profile["profile_id"], "identity_locked": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
