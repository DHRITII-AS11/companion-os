"""Optional live Blender/FFmpeg runtime smoke tests for the supported Linux CI runner.

These checks exercise the real Blender rig exporter and FFmpeg encoder. They do not
replace visual QA or validation on the operator's target workstation.
"""
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUN_LIVE = os.getenv("COMPANION_RUN_CHARACTER_RUNTIME_TESTS") == "1"
BLENDER = shutil.which(os.getenv("BLENDER_BIN", "blender"))
FFMPEG = shutil.which("ffmpeg")


pytestmark = pytest.mark.skipif(
    not RUN_LIVE or not BLENDER or not FFMPEG,
    reason="live Blender/FFmpeg checks require the dedicated CI runtime step",
)


def _glb_json(path: Path) -> dict:
    raw = path.read_bytes()
    assert raw[:4] == b"glTF", "Blender output is not a GLB container"
    version, total_length = struct.unpack_from("<II", raw, 4)
    assert version == 2 and total_length == len(raw)
    chunk_length, chunk_type = struct.unpack_from("<II", raw, 12)
    assert chunk_type == 0x4E4F534A
    return json.loads(raw[20:20 + chunk_length].decode("utf-8").rstrip(" \x00"))


def test_blender_generates_rigged_glb_with_animation_and_morph_targets(tmp_path):
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({
        "name": "CI Companion",
        "style": "cartoon",
        "palette": ["#6655aa", "#ccbbee", "#f4eafc"],
        "hair": "midnight blue",
        "eyes": "violet",
    }), encoding="utf-8")
    output = tmp_path / "companion.glb"
    script = ROOT / "assets" / "blender" / "create_companion.py"
    result = subprocess.run(
        [BLENDER, "--background", "--python-exit-code", "1", "--python", str(script),
         "--", "--profile", str(profile), "--output", str(output)],
        capture_output=True, text=True, timeout=360, check=False,
    )
    assert result.returncode == 0, (result.stdout[-6000:] + "\\n" + result.stderr[-6000:])
    assert output.is_file() and output.stat().st_size > 50_000, result.stdout[-2000:]
    assert output.with_suffix(".blend").is_file()
    gltf = _glb_json(output)
    assert gltf.get("skins"), "Exported GLB must include a rig skin"
    assert any(
        "JOINTS_0" in primitive.get("attributes", {})
        and "WEIGHTS_0" in primitive.get("attributes", {})
        for mesh in gltf.get("meshes", [])
        for primitive in mesh.get("primitives", [])
    ), "At least one exported mesh must be weighted to the rig skeleton"
    animation_names = {item.get("name", "") for item in gltf.get("animations", [])}
    assert animation_names and any("Idle" in name for name in animation_names), (
        f"Exported GLB must include the idle animation clip; found {sorted(animation_names)}"
    )
    morph_target_counts = [
        len(primitive.get("targets", []))
        for mesh in gltf.get("meshes", [])
        for primitive in mesh.get("primitives", [])
    ]
    assert max(morph_target_counts, default=0) >= 8, (
        "Exported GLB must include multiple facial morph targets, not only a static face"
    )


def test_ffmpeg_encodes_a_valid_mp4_container(tmp_path):
    output = tmp_path / "runtime-smoke.mp4"
    subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "color=c=black:s=256x256:d=0.5", "-an", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", str(output)],
        capture_output=True, text=True, timeout=90, check=True,
    )
    assert output.is_file() and output.stat().st_size > 1000
