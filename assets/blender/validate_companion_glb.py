#!/usr/bin/env python3
"""Validate the structural contents of a Companion OS GLB without third-party packages."""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

MAGIC = b"glTF"
JSON_CHUNK = 0x4E4F534A
REQUIRED_VISEMES = {
    "viseme_aa", "viseme_ee", "viseme_oh",
    "viseme_fv", "viseme_mbp", "viseme_rest",
}
REQUIRED_EXPRESSIONS = {
    "smile", "happy", "sad", "angry", "surprised", "thinking", "blink",
}
REQUIRED_CLIPS = {
    "Companion_Idle", "Companion_Wave", "Companion_Present",
    "Companion_Point", "Companion_Think", "Companion_Talk_Demo",
}
REQUIRED_CHARACTER_NODES = {
    "Companion_Rig", "Companion_Body_Skinned", "Hair_Cap",
    "EyeWhite.L", "EyeWhite.R", "Iris.L", "Iris.R",
    "Nose.Bridge", "Mouth_Visemes",
}


class ValidationError(Exception):
    """Raised when a GLB container cannot be parsed safely."""


def load_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20:
        raise ValidationError("file is too small to be a GLB 2.0 container")
    magic, version, declared_length = struct.unpack_from("<4sII", data, 0)
    if magic != MAGIC:
        raise ValidationError("invalid GLB magic; expected 'glTF'")
    if version != 2:
        raise ValidationError(f"unsupported GLB version {version}; expected 2")
    if declared_length != len(data):
        raise ValidationError(
            f"header length {declared_length} does not match file size {len(data)}"
        )

    offset = 12
    document = None
    while offset + 8 <= len(data):
        chunk_length, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        end = offset + chunk_length
        if end > len(data):
            raise ValidationError("GLB chunk extends beyond declared file length")
        chunk = data[offset:end]
        offset = end
        if chunk_type == JSON_CHUNK:
            if document is not None:
                raise ValidationError("GLB contains multiple JSON chunks")
            try:
                document = json.loads(chunk.rstrip(b" \t\r\n\0").decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValidationError(f"invalid GLB JSON chunk: {exc}") from exc

    if offset != len(data):
        raise ValidationError("trailing bytes or malformed GLB chunk alignment")
    if not isinstance(document, dict):
        raise ValidationError("GLB JSON chunk is missing")
    return document


def validate(document: dict, require_full: bool = True) -> list[str]:
    errors: list[str] = []
    if (document.get("asset") or {}).get("version") != "2.0":
        errors.append("asset.version must be '2.0'")

    meshes = document.get("meshes") or []
    nodes = document.get("nodes") or []
    skins = document.get("skins") or []
    animations = document.get("animations") or []
    if not meshes:
        errors.append("no meshes found")
    if not skins:
        errors.append("no skin/armature found")
    if not animations:
        errors.append("no animation clips found")

    target_names: set[str] = set()
    for item in [*meshes, *nodes]:
        target_names.update(
            str(name) for name in (item.get("extras") or {}).get("targetNames", [])
        )
    if require_full:
        missing = sorted(REQUIRED_VISEMES - target_names)
        if missing:
            errors.append("missing facial viseme morph targets: " + ", ".join(missing))
        missing_expressions = sorted(REQUIRED_EXPRESSIONS - target_names)
        if missing_expressions:
            errors.append("missing facial expression morph targets: " + ", ".join(missing_expressions))
        clip_names = {str(item.get("name", "")) for item in animations}
        missing_clips = sorted(REQUIRED_CLIPS - clip_names)
        if missing_clips:
            errors.append("missing named animation clips: " + ", ".join(missing_clips))
        node_names = {str(item.get("name", "")) for item in nodes}
        missing_nodes = sorted(REQUIRED_CHARACTER_NODES - node_names)
        if missing_nodes:
            errors.append("missing character model components: " + ", ".join(missing_nodes))
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument(
        "--structural-only",
        action="store_true",
        help="check GLB container, meshes, skin and animations only",
    )
    args = parser.parse_args()

    try:
        document = load_glb(args.glb)
        errors = validate(document, require_full=not args.structural_only)
    except (OSError, ValidationError) as exc:
        print(f"GLB validation FAILED: {exc}", file=sys.stderr)
        return 1

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print("GLB validation FAILED", file=sys.stderr)
        return 1

    morph_names = sorted({
        str(name)
        for item in [*(document.get("meshes") or []), *(document.get("nodes") or [])]
        for name in (item.get("extras") or {}).get("targetNames", [])
    })
    print(json.dumps({
        "result": "PASS",
        "file": str(args.glb),
        "bytes": args.glb.stat().st_size,
        "meshes": len(document.get("meshes", [])),
        "skins": len(document.get("skins", [])),
        "animations": [item.get("name", "") for item in document.get("animations", [])],
        "morph_target_names": morph_names,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
