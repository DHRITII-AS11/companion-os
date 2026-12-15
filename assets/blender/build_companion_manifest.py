#!/usr/bin/env python3
"""Build a versioned, integrity-bearing manifest for a validated Companion GLB."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from validate_companion_glb import load_glb, validate

CLIP_ALIASES = {
    "idle": "Companion_Idle",
    "greeting_wave": "Companion_Wave",
    "presenting": "Companion_Present",
    "pointing": "Companion_Point",
    "thinking": "Companion_Think",
    "speaking_demo": "Companion_Talk_Demo",
}
VISEMES = ("viseme_aa", "viseme_ee", "viseme_oh", "viseme_fv", "viseme_mbp", "viseme_rest")


def build_manifest(asset: Path, blender_version: str) -> dict:
    document = load_glb(asset)
    errors = validate(document, require_full=True)
    if errors:
        raise ValueError("GLB is not eligible for manifest generation: " + "; ".join(errors))

    names = {
        str(name)
        for item in [*(document.get("meshes") or []), *(document.get("nodes") or [])]
        for name in (item.get("extras") or {}).get("targetNames", [])
    }
    clips = {str(item.get("name", "")) for item in document.get("animations", [])}
    skin = (document.get("skins") or [{}])[0]
    nodes = document.get("nodes") or []
    joints = skin.get("joints") or []
    root_bone = nodes[joints[0]].get("name", "root") if joints and joints[0] < len(nodes) else "root"

    digest = hashlib.sha256(asset.read_bytes()).hexdigest()
    return {
        "schema_version": "1.0",
        "character_id": "companion-primary",
        "character_version": "0.1.0-poc",
        "asset": {
            "format": "glb",
            "uri": asset.name,
            "sha256": digest,
            "bytes": asset.stat().st_size,
        },
        "identity": {
            "style": "procedural_stylized_poc",
            "palette": ["#071A35", "#12C8E8", "#596BFF"],
            "identity_locked": False,
        },
        "rig": {
            "skeleton": skin.get("name") or "CompanionRig",
            "root_bone": root_bone,
        },
        "morph_targets": {name: name for name in sorted(names) if name in VISEMES or name in {
            "smile", "happy", "sad", "angry", "surprised", "thinking", "blink"
        }},
        "animations": {key: value for key, value in CLIP_ALIASES.items() if value in clips},
        "provenance": {
            "authoring_tool": blender_version,
            "source_scene": "companion.blend",
            "external_assets": [],
            "licence_review": "procedural_poc; repository_distribution_licence_still_required",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--blender-version", default="Blender 4.x")
    args = parser.parse_args()

    manifest = build_manifest(args.glb, args.blender_version)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({
        "result": "PASS",
        "manifest": str(args.output),
        "asset_sha256": manifest["asset"]["sha256"],
        "asset_bytes": manifest["asset"]["bytes"],
        "animation_aliases": manifest["animations"],
        "morph_targets": list(manifest["morph_targets"]),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
