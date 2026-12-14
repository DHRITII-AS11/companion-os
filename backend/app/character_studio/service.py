"""Local-first Character Studio services: identity, dialogue, voice, timeline and rendering.

Optional heavy runtimes are loaded only when configured. The deterministic SVG and
browser speech paths keep the application usable without model weights or credentials.
"""
from __future__ import annotations

import json
import base64
import hashlib
import math
import os
import re
import shutil
import subprocess
import uuid
import wave
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Resource

BACKEND_ROOT = Path(__file__).resolve().parents[2]
STORAGE_ROOT = Path(os.getenv("COMPANION_STORAGE_DIR", str(BACKEND_ROOT / "storage"))) / "character_studio"
CHARACTER_DIR = STORAGE_ROOT / "characters"
PROJECT_DIR = STORAGE_ROOT / "projects"
AUDIO_DIR = STORAGE_ROOT / "audio"
RENDER_DIR = STORAGE_ROOT / "renders"
for _path in (CHARACTER_DIR, PROJECT_DIR, AUDIO_DIR, RENDER_DIR):
    _path.mkdir(parents=True, exist_ok=True)

EMOTIONS = {"neutral", "friendly", "happy", "excited", "serious", "sad", "angry", "surprised", "confused", "thinking", "listening"}
GESTURES = {"idle", "wave", "presenting", "point", "nod", "think", "clap", "walk", "sit", "stand"}
PERSONALITIES = {"friendly_tutor", "professional_assistant", "anime_companion", "strict_mentor", "storyteller", "technical_expert"}
VISEME_MAP = {
    "a": "aa", "e": "ee", "i": "ee", "o": "oh", "u": "oh",
    "f": "fv", "v": "fv", "m": "mbp", "b": "mbp", "p": "mbp",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resource(db: Session, resource_type: str, resource_id: int) -> Resource:
    row = db.get(Resource, resource_id)
    if not row or row.resource_type != resource_type:
        raise ValueError(f"{resource_type.replace('_', ' ').title()} not found")
    return row


def _character_payload(payload: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "name": str(payload.get("name", "Mira"))[:80],
        "description": str(payload.get("description", "A friendly learning companion"))[:2000],
        "style": str(payload.get("style", "anime"))[:40],
        "presentation": str(payload.get("presentation", "feminine"))[:40],
        "age_appearance": str(payload.get("age_appearance", "adult"))[:40],
        "hair": str(payload.get("hair", "long midnight-blue"))[:100],
        "eyes": str(payload.get("eyes", "violet"))[:80],
        "outfit": str(payload.get("outfit", "lavender tutor outfit"))[:120],
        "palette": payload.get("palette", ["#b9a6e8", "#d9c9f4", "#f4eafc"]),
        "personality": payload.get("personality", "friendly_tutor"),
        "language": str(payload.get("language", "en-IN"))[:20],
        "voice": payload.get("voice", {"engine": "auto", "voice_id": "", "pitch": 1.0, "speed": 1.0}),
        "knowledge_role": str(payload.get("knowledge_role", "general tutor"))[:120],
        "gesture_preferences": payload.get("gesture_preferences", ["wave", "presenting", "point"]),
        "expression_preferences": payload.get("expression_preferences", ["friendly", "happy", "thinking"]),
        "reference_assets": payload.get("reference_assets", []),
    }
    if allowed["style"] not in {"anime", "cartoon", "semi_realistic", "realistic_3d"}:
        raise ValueError("Unsupported character style")
    if allowed["personality"] not in PERSONALITIES:
        raise ValueError("Unsupported personality preset")
    if not isinstance(allowed["palette"], list) or not 1 <= len(allowed["palette"]) <= 8 or any(not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in allowed["palette"]):
        raise ValueError("Palette must contain 1–8 six-digit hexadecimal colors")
    if allowed["language"] not in {"en-IN", "hi-IN", "en-US", "en-GB"}:
        raise ValueError("Unsupported character language")
    if allowed["presentation"] not in {"feminine", "masculine", "androgynous"}:
        raise ValueError("Presentation must be feminine, masculine or androgynous")
    if not isinstance(allowed["gesture_preferences"], list) or len(allowed["gesture_preferences"]) > 10 or any(item not in GESTURES for item in allowed["gesture_preferences"]):
        raise ValueError("Gesture preferences contain an unsupported gesture")
    if not isinstance(allowed["expression_preferences"], list) or len(allowed["expression_preferences"]) > 10 or any(item not in EMOTIONS for item in allowed["expression_preferences"]):
        raise ValueError("Expression preferences contain an unsupported expression")
    if not isinstance(allowed["voice"], dict):
        raise ValueError("Voice configuration must be an object")
    voice = dict(allowed["voice"])
    engine = str(voice.get("engine", "auto")).lower()
    if engine not in {"auto", "espeak", "piper"}: raise ValueError("Unsupported local voice engine")
    try:
        speed = float(voice.get("speed", 1.0)); pitch = float(voice.get("pitch", 1.0))
    except (TypeError, ValueError) as exc: raise ValueError("Voice speed and pitch must be numeric") from exc
    if not math.isfinite(speed) or not math.isfinite(pitch) or not 0.5 <= speed <= 2.0 or not 0.5 <= pitch <= 2.0:
        raise ValueError("Voice speed and pitch must be between 0.5 and 2.0")
    allowed["voice"] = {"engine":engine,"voice_id":str(voice.get("voice_id", ""))[:80],"speed":speed,"pitch":pitch}
    references = allowed["reference_assets"]
    if not isinstance(references, list) or len(references) > 20 or any(not isinstance(item,str) or not re.fullmatch(r"[a-f0-9-]{20,80}\.(?:png|jpg|jpeg|webp)",item) for item in references):
        raise ValueError("Reference asset list is invalid")
    return allowed


def _svg_avatar(character: dict[str, Any], expression: str = "neutral", gesture: str = "idle", viseme: str = "rest") -> str:
    palette = character.get("palette") or ["#b9a6e8", "#d9c9f4", "#f4eafc"]
    primary = palette[0] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(palette[0])) else "#b9a6e8"
    secondary = palette[1] if len(palette) > 1 and re.fullmatch(r"#[0-9a-fA-F]{6}", str(palette[1])) else "#d9c9f4"
    hair = str(character.get("hair", "midnight-blue"))
    hair_color = "#263348" if "blue" in hair.lower() or "black" in hair.lower() else "#76543f"
    eye_color = "#654c9c" if "violet" in str(character.get("eyes", "")).lower() else "#344b66"
    mouth = {"happy": "M165 228 Q200 258 235 228", "excited": "M165 225 Q200 275 235 225", "sad": "M165 246 Q200 220 235 246", "surprised": "M188 230 Q200 260 212 230", "angry": "M170 244 L230 244"}.get(expression, "M175 238 Q200 248 225 238")
    mouth = {"aa": "M185 228 Q200 270 215 228 Q200 214 185 228Z", "ee": "M170 238 Q200 250 230 238", "oh": "M185 230 Q200 270 215 230 Q200 216 185 230Z", "fv": "M172 238 Q200 242 228 238", "mbp": "M175 240 L225 240", "rest": mouth}.get(viseme, mouth)
    arm = "M105 340 Q55 270 80 220" if gesture == "wave" else "M105 340 Q60 320 65 270" if gesture == "point" else "M105 340 Q80 390 90 420"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="720" viewBox="0 0 400 450">
<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="{secondary}"/><stop offset="1" stop-color="#f7f2ff"/></linearGradient><linearGradient id="cloth" x2="1" y2="1"><stop stop-color="{primary}"/><stop offset="1" stop-color="#8f7bc4"/></linearGradient></defs>
<rect width="400" height="450" rx="28" fill="url(#bg)"/><circle cx="200" cy="170" r="130" fill="#fff" opacity=".24"/>
<path d="M95 450 Q92 330 140 315 L260 315 Q308 330 305 450Z" fill="url(#cloth)"/><path d="{arm}" fill="none" stroke="#edc4b4" stroke-width="25" stroke-linecap="round"/><path d="M295 340 Q340 320 335 270" fill="none" stroke="#edc4b4" stroke-width="25" stroke-linecap="round"/>
<rect x="183" y="270" width="34" height="58" rx="15" fill="#edc4b4"/><ellipse cx="200" cy="190" rx="91" ry="111" fill="#f2cbb9"/>
<path d="M108 195 Q88 66 200 62 Q312 65 292 195 Q285 115 250 115 Q210 80 150 122 Q125 150 108 195Z" fill="{hair_color}"/><path d="M112 160 Q83 250 122 315 Q105 230 140 190Z" fill="{hair_color}"/><path d="M288 160 Q317 250 278 315 Q295 230 260 190Z" fill="{hair_color}"/>
<ellipse cx="165" cy="190" rx="12" ry="18" fill="{eye_color}"/><ellipse cx="235" cy="190" rx="12" ry="18" fill="{eye_color}"/><circle cx="169" cy="184" r="4" fill="white"/><circle cx="239" cy="184" r="4" fill="white"/>
<path d="M190 215 Q200 220 210 215" fill="none" stroke="#d99e91" stroke-width="3"/><path d="{mouth}" fill="none" stroke="#9d5968" stroke-width="5" stroke-linecap="round"/>
<path d="M142 260 Q200 286 258 260" fill="none" stroke="#dcae9f" stroke-width="2" opacity=".5"/><text x="200" y="425" text-anchor="middle" font-family="Arial" font-size="15" fill="#55476d">{escape(str(character.get('name', 'Companion')))}</text></svg>'''


def create_character(db: Session, data: dict[str, Any]) -> dict[str, Any]:
    payload = _character_payload(data)
    payload.update({"character_uuid": str(uuid.uuid4()), "version": 1, "created_at": utc_now(), "updated_at": utc_now(), "identity_fingerprint": str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps({k: payload[k] for k in ("style", "hair", "eyes", "outfit", "palette")}, sort_keys=True)))})
    row = Resource(resource_type="character", title=payload["name"], payload=payload)
    db.add(row); db.commit(); db.refresh(row)
    folder = CHARACTER_DIR / str(row.id); folder.mkdir(parents=True, exist_ok=True)
    (folder / "portrait.svg").write_text(_svg_avatar(payload), encoding="utf-8")
    return character_view(row)


def character_view(row: Resource) -> dict[str, Any]:
    return {"id": row.id, "title": row.title, "status": row.status, **row.payload, "portrait_url": f"/api/v1/character-studio/characters/{row.id}/portrait.svg"}


def list_characters(db: Session) -> list[dict[str, Any]]:
    rows = db.scalars(select(Resource).where(Resource.resource_type == "character").order_by(Resource.updated_at.desc())).all()
    return [character_view(row) for row in rows]


def get_character(db: Session, character_id: int) -> Resource:
    return _resource(db, "character", character_id)


def update_character(db: Session, character_id: int, changes: dict[str, Any]) -> dict[str, Any]:
    row = get_character(db, character_id)
    merged = {**row.payload, **changes}
    payload = _character_payload(merged)
    payload.update({k: row.payload[k] for k in ("character_uuid", "created_at") if k in row.payload})
    history = list(row.payload.get("profile_versions", []))
    history.append({"version": int(row.payload.get("version", 1)), "saved_at": row.payload.get("updated_at", row.payload.get("created_at")), "profile": {k: v for k, v in row.payload.items() if k not in {"profile_versions", "reference_assets"}}})
    payload["profile_versions"] = history[-20:]
    payload["identity_fingerprint"] = str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps({k: payload[k] for k in ("style", "hair", "eyes", "outfit", "palette")}, sort_keys=True)))
    payload["version"] = int(row.payload.get("version", 1)) + 1
    payload["updated_at"] = utc_now()
    row.payload = payload; row.title = payload["name"]
    db.commit(); db.refresh(row)
    folder = CHARACTER_DIR / str(row.id); folder.mkdir(parents=True, exist_ok=True)
    (folder / "portrait.svg").write_text(_svg_avatar(payload), encoding="utf-8")
    return character_view(row)


def character_versions(db: Session, character_id: int) -> list[dict[str, Any]]:
    row = get_character(db, character_id)
    return [{"index": index, "version": item.get("version"), "saved_at": item.get("saved_at")} for index, item in enumerate(row.payload.get("profile_versions", []))]


def restore_character_version(db: Session, character_id: int, version_index: int) -> dict[str, Any]:
    row = get_character(db, character_id)
    history = list(row.payload.get("profile_versions", []))
    if version_index < 0 or version_index >= len(history): raise ValueError("Character version not found")
    selected = history.pop(version_index).get("profile", {})
    current = {k: v for k, v in row.payload.items() if k not in {"profile_versions", "reference_assets"}}
    history.append({"version": int(row.payload.get("version", 1)), "saved_at": utc_now(), "profile": current})
    payload = _character_payload({**selected, "reference_assets": row.payload.get("reference_assets", [])})
    payload.update({"character_uuid": row.payload.get("character_uuid"), "created_at": row.payload.get("created_at"), "profile_versions": history[-20:], "version": int(row.payload.get("version", 1)) + 1, "updated_at": utc_now()})
    payload["identity_fingerprint"] = str(uuid.uuid5(uuid.NAMESPACE_URL, json.dumps({k: payload[k] for k in ("style", "hair", "eyes", "outfit", "palette")}, sort_keys=True)))
    row.payload = payload; row.title = payload["name"]
    db.commit(); db.refresh(row)
    (CHARACTER_DIR / str(row.id)).mkdir(parents=True, exist_ok=True)
    (CHARACTER_DIR / str(row.id) / "portrait.svg").write_text(_svg_avatar(payload), encoding="utf-8")
    return character_view(row)


def generate_character_image(character: dict[str, Any], prompt: str = "", reference_path: str | None = None) -> dict[str, Any]:
    """Generate an image using an optional local Diffusers model; SVG is the deterministic fallback."""
    model_path = os.getenv("COMPANION_DIFFUSION_MODEL", "").strip()
    output = CHARACTER_DIR / str(character["id"])
    output.mkdir(parents=True, exist_ok=True)
    image_path = output / "generated.png"
    if model_path:
        try:
            import torch
            from diffusers import StableDiffusionPipeline, StableDiffusionImg2ImgPipeline
            dtype = torch.float16 if torch.cuda.is_available() else torch.float32
            pipeline_cls = StableDiffusionImg2ImgPipeline if reference_path else StableDiffusionPipeline
            pipe = pipeline_cls.from_pretrained(model_path, torch_dtype=dtype, local_files_only=True)
            if torch.cuda.is_available(): pipe = pipe.to("cuda")
            else: pipe = pipe.to("cpu")
            identity_text = ", ".join([character.get("style", "anime"), character.get("description", ""), character.get("hair", ""), character.get("eyes", ""), character.get("outfit", ""), "consistent character design, preserve face and hairstyle, clean studio lighting"])
            prompt_text = f"{identity_text}, {prompt[:1000]}".strip(", ")
            # Stable per-character seed makes repeated generations reproducible. A supplied
            # reference image remains the stronger identity-conditioning signal.
            identity = str(character.get("character_uuid") or character.get("identity_fingerprint") or character.get("id"))
            seed = int.from_bytes(hashlib.sha256(identity.encode("utf-8")).digest()[:4], "big")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            generator = torch.Generator(device=device).manual_seed(seed)
            if reference_path:
                from PIL import Image
                import inspect
                params = inspect.signature(pipe.__call__).parameters
                with Image.open(reference_path) as source_image:
                    reference_image = source_image.convert("RGB")
                    kwargs = {"prompt": prompt_text, "image": reference_image, "strength": 0.42, "guidance_scale": 7.0, "generator": generator}
                    if "num_inference_steps" in params: kwargs["num_inference_steps"] = 28
                    result = pipe(**kwargs)
            else:
                result = pipe(prompt_text, num_inference_steps=28, guidance_scale=7.0, width=512, height=768, generator=generator)
            result.images[0].save(image_path)
            return {"mode": "local-diffusers", "image": str(image_path), "seed": seed, "message": "Image generated by the configured local model with a stable per-character seed."}
        except Exception as exc:
            return {"mode": "svg-fallback", "image": str(output / "portrait.svg"), "warning": f"Local diffusion generation failed: {type(exc).__name__}: {exc}"}
    (output / "portrait.svg").write_text(_svg_avatar(character), encoding="utf-8")
    return {"mode": "procedural-svg", "image": str(output / "portrait.svg"), "message": "Procedural identity portrait generated; configure local Diffusers weights for neural image generation."}


def parse_script(script: str, default_character_id: int | None = None) -> dict[str, Any]:
    if len(script) > 100_000:
        raise ValueError("Script exceeds 100,000 characters")
    scenes: list[dict[str, Any]] = []
    dialogue_count = 0
    total_dialogue_chars = 0
    scene = {"scene_id": "scene_001", "background": "soft_classroom", "dialogue": []}
    current_speaker = "Companion"
    for raw in script.splitlines():
        line = raw.strip()
        if not line: continue
        if line.lower().startswith("scene ") or line.startswith("# "):
            if scene["dialogue"]: scenes.append(scene)
            scene = {"scene_id": f"scene_{len(scenes)+1:03d}", "background": "soft_classroom", "title": line.lstrip("# ")[:120], "dialogue": []}
            continue
        if line.lower().startswith("background:"):
            scene["background"] = re.sub(r"[^a-zA-Z0-9 _-]", "", line.split(":", 1)[1]).strip()[:80] or "soft_classroom"
            continue
        match = re.match(r"^([^:\[]+):\s*(.*)$", line)
        if match:
            current_speaker, line = match.group(1).strip()[:80], match.group(2).strip()
        emotion_match = re.search(r"\[emotion=([a-z_]+)\]", line, re.I)
        gesture_match = re.search(r"\[gesture=([a-z_]+)\]", line, re.I)
        emotion = (emotion_match.group(1).lower() if emotion_match else "friendly")
        gesture = (gesture_match.group(1).lower() if gesture_match else "presenting")
        line = re.sub(r"\[(?:emotion|gesture)=[^\]]+\]", "", line).strip()
        if line:
            if emotion not in EMOTIONS: emotion = "neutral"
            if gesture not in GESTURES: gesture = "idle"
            line = line[:4000]
            dialogue_count += 1; total_dialogue_chars += len(line)
            if dialogue_count > 250 or total_dialogue_chars > 30000: raise ValueError("Script exceeds the 250-line / 30,000 dialogue-character production limits")
            scene["dialogue"].append({"speaker": current_speaker, "character_id": default_character_id, "text": line, "emotion": emotion, "gesture": gesture, "voice_id": "default"})
    if scene["dialogue"]: scenes.append(scene)
    if not scenes: raise ValueError("No dialogue found. Use 'Speaker: dialogue' lines or plain text.")
    return {"project": "Untitled Character Scene", "scenes": scenes, "created_at": utc_now(), "schema_version": 1}


def _grapheme_visemes(text: str, duration_ms: int) -> list[dict[str, Any]]:
    chars = [c.lower() for c in text if c.isalpha()]
    if not chars: return [{"at_ms": 0, "duration_ms": max(100, duration_ms), "viseme": "rest"}]
    # Deterministic grapheme timing is an approximation, not forced phoneme alignment.
    chars = chars[:2500]
    step = max(20.0, duration_ms / max(1, len(chars)))
    cues = []
    for index, char in enumerate(chars):
        at_ms = int(index * step)
        cue_duration = max(20, min(duration_ms - at_ms, int(step + 0.5)))
        cues.append({"at_ms": at_ms, "duration_ms": cue_duration, "viseme": VISEME_MAP.get(char, "rest")})
    return cues


def _speech_visemes(text: str, duration_ms: int, language: str) -> tuple[list[dict[str, Any]], str]:
    try:
        from phonemizer import phonemize
        lang = "hi" if language.lower().startswith("hi") else "en-us"
        from phonemizer.separator import Separator
        phonemes = phonemize(text, language=lang, backend="espeak", separator=Separator(phone=" ", word=" | ", syllable=""), strip=True, preserve_punctuation=False)
        tokens = [token for token in phonemes.replace("|", " ").split() if token]
        if tokens:
            vowel_open = set("ɑɐɒaæʌəɜɞɚ")
            vowel_wide = set("iɪeɛɜj")
            vowel_round = set("uʊoɔɵɤ")
            labials = set("mmbp")
            labiodentals = set("fv")
            step = max(20.0, duration_ms / len(tokens))
            cues = []
            for index, token in enumerate(tokens[:2500]):
                first = token[0].lower()
                if first in vowel_open: viseme = "aa"
                elif first in vowel_wide: viseme = "ee"
                elif first in vowel_round: viseme = "oh"
                elif first in labiodentals: viseme = "fv"
                elif first in labials: viseme = "mbp"
                else: viseme = "rest"
                at = int(index * step)
                cues.append({"at_ms": at, "duration_ms": max(20, min(duration_ms-at, int(step+0.5))), "viseme": viseme})
            return cues, "phonemizer-estimated"
    except Exception:
        pass
    return _grapheme_visemes(text, duration_ms), "grapheme-estimated"




def generate_character_sheet(character: dict[str, Any], kind: str) -> dict[str, Any]:
    """Create persistent expression/pose reference sheets; procedural fallback is deterministic."""
    if kind == "expressions":
        variants = [("Neutral", "neutral", "idle"), ("Friendly", "friendly", "idle"), ("Happy", "happy", "idle"), ("Excited", "excited", "wave"), ("Sad", "sad", "idle"), ("Angry", "angry", "point"), ("Thinking", "thinking", "think")]
    elif kind == "poses":
        variants = [("Idle", "neutral", "idle"), ("Wave", "friendly", "wave"), ("Present", "friendly", "presenting"), ("Point", "thinking", "point"), ("Think", "thinking", "think"), ("Nod", "friendly", "nod")]
    else:
        raise ValueError("Sheet kind must be expressions or poses")
    width, cell_w, cell_h = 900, 300, 330
    rows = math.ceil(len(variants) / 3)
    panels = []
    for index, (label, expression, gesture) in enumerate(variants):
        x, y = (index % 3) * cell_w, (index // 3) * cell_h
        avatar = _svg_avatar(character, expression, gesture)
        encoded = base64.b64encode(avatar.encode("utf-8")).decode("ascii")
        panels.append(f'<rect x="{x+8}" y="{y+8}" width="284" height="314" rx="16" fill="#ffffff" opacity=".72"/><image href="data:image/svg+xml;base64,{encoded}" x="{x+22}" y="{y+18}" width="256" height="288" preserveAspectRatio="xMidYMid meet"/><text x="{x+150}" y="{y+310}" text-anchor="middle" font-family="Arial" font-size="14" fill="#493f60">{escape(label)}</text>')
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{rows*cell_h}" viewBox="0 0 {width} {rows*cell_h}"><rect width="100%" height="100%" fill="#e8e1f2"/>{"".join(panels)}</svg>'
    folder = CHARACTER_DIR / str(character["id"]) / "sheets"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{kind}.svg"
    path.write_text(svg, encoding="utf-8")
    return {"kind": kind, "path": str(path), "url": f"/api/v1/character-studio/characters/{character['id']}/sheets/{kind}.svg", "variants": [item[0] for item in variants], "width": width, "height": rows*cell_h, "mode": "procedural-reference-sheet"}

def _textgrid_to_visemes(textgrid_path: Path, duration_ms: int) -> list[dict[str, Any]]:
    """Convert MFA TextGrid phone intervals to browser/Blender viseme cues."""
    source = textgrid_path.read_text(encoding="utf-8", errors="replace")
    # MFA TextGrids contain interval blocks with xmin/xmax/text fields. Parse each
    # block independently so tier metadata cannot be mistaken for a phone interval.
    blocks = re.split(r"(?=\s*intervals \[\d+\]:)", source)
    cues: list[dict[str, Any]] = []
    vowel_open = set("ɑɐɒaæʌəɜɞɚ")
    vowel_wide = set("iɪeɛɜj")
    vowel_round = set("uʊoɔɵɤ")
    for block in blocks:
        if "intervals [" not in block:
            continue
        start = re.search(r"\bxmin\s*=\s*([0-9.]+)", block)
        end = re.search(r"\bxmax\s*=\s*([0-9.]+)", block)
        label = re.search(r'\btext\s*=\s*"([^"]*)"', block)
        if not (start and end and label):
            continue
        phone = label.group(1).strip().lower()
        if not phone or phone in {"sil", "sp", "spn", "", "pau"}:
            viseme = "rest"
        elif phone[0] in vowel_open:
            viseme = "aa"
        elif phone[0] in vowel_wide:
            viseme = "ee"
        elif phone[0] in vowel_round:
            viseme = "oh"
        elif phone[0] in "fv":
            viseme = "fv"
        elif phone[0] in "bmp":
            viseme = "mbp"
        else:
            viseme = "rest"
        at_ms = max(0, int(float(start.group(1)) * 1000))
        end_ms = min(duration_ms, max(at_ms + 1, int(float(end.group(1)) * 1000)))
        if at_ms >= duration_ms:
            continue
        cues.append({"at_ms": at_ms, "duration_ms": max(1, end_ms - at_ms), "viseme": viseme, "phoneme": phone})
    cues.sort(key=lambda cue: cue["at_ms"])
    # Merge adjacent identical visemes to reduce animation key density.
    merged: list[dict[str, Any]] = []
    for cue in cues:
        if merged and merged[-1]["viseme"] == cue["viseme"] and cue["at_ms"] <= merged[-1]["at_ms"] + merged[-1]["duration_ms"] + 12:
            merged[-1]["duration_ms"] = max(merged[-1]["duration_ms"], cue["at_ms"] + cue["duration_ms"] - merged[-1]["at_ms"])
        else:
            merged.append(dict(cue))
    return merged or [{"at_ms": 0, "duration_ms": max(1, duration_ms), "viseme": "rest"}]


def forced_align_audio(audio_bytes: bytes, transcript: str, language: str = "en") -> dict[str, Any]:
    """Run optional Montreal Forced Aligner against explicitly configured local models."""
    if not audio_bytes or len(audio_bytes) > 25 * 1024 * 1024:
        raise ValueError("Audio upload must be between 1 byte and 25 MB")
    if not transcript.strip() or len(transcript) > 12000:
        raise ValueError("Transcript must contain 1–12,000 characters")
    mfa_bin = os.getenv("COMPANION_MFA_BIN", "mfa")
    executable = shutil.which(mfa_bin) or (mfa_bin if Path(mfa_bin).is_file() else None)
    dictionary = os.getenv("COMPANION_MFA_DICTIONARY", "").strip()
    acoustic_model = os.getenv("COMPANION_MFA_ACOUSTIC_MODEL", "").strip()
    if not executable or not dictionary or not acoustic_model:
        raise RuntimeError("Forced alignment requires MFA plus COMPANION_MFA_DICTIONARY and COMPANION_MFA_ACOUSTIC_MODEL")
    job_id = str(uuid.uuid4())
    job_dir = AUDIO_DIR / f"alignment_{job_id}"
    job_dir.mkdir(parents=True, exist_ok=False)
    audio_path = job_dir / "input.wav"
    transcript_path = job_dir / "input.lab"
    output_path = job_dir / "aligned.TextGrid"
    audio_path.write_bytes(audio_bytes)
    transcript_path.write_text(transcript.strip(), encoding="utf-8")
    try:
        with wave.open(str(audio_path), "rb") as audio:
            if audio.getnchannels() not in {1, 2} or audio.getframerate() < 8000 or audio.getframerate() > 96000:
                raise ValueError("WAV must use 1–2 channels and an 8–96 kHz sample rate")
            duration_ms = int(audio.getnframes() / audio.getframerate() * 1000)
            if duration_ms <= 0 or duration_ms > 300_000:
                raise ValueError("Audio duration must be between 1 ms and 5 minutes")
    except (wave.Error, EOFError) as exc:
        raise ValueError("Audio upload must be a valid PCM WAV file") from exc
    try:
        subprocess.run([str(executable), "align_one", str(audio_path), str(transcript_path), dictionary, acoustic_model, str(output_path), "--clean"],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, check=True, text=True)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Forced alignment exceeded the five-minute execution limit") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "")[-1200:]
        raise RuntimeError(f"MFA alignment failed: {detail}") from exc
    if not output_path.is_file():
        raise RuntimeError("MFA completed without producing a TextGrid alignment")
    cues = _textgrid_to_visemes(output_path, duration_ms)
    result = {"alignment_id": job_id, "duration_ms": duration_ms, "language": language, "alignment_mode": "montreal-forced-aligner", "visemes": cues, "textgrid_url": f"/api/v1/character-studio/alignment/{job_id}.TextGrid"}
    (job_dir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result

def synthesize_speech(text: str, character: dict[str, Any], language: str | None = None) -> dict[str, Any]:
    if not text.strip() or len(text) > 12_000: raise ValueError("Speech text must contain 1–12,000 characters")
    voice = character.get("voice", {}) or {}
    language = language or character.get("language", "en-IN")
    file_id = str(uuid.uuid4())
    wav_path = AUDIO_DIR / f"{file_id}.wav"
    engine = str(voice.get("engine", "auto")).lower()
    piper_bin = os.getenv("COMPANION_PIPER_BIN", "piper")
    piper_model = os.getenv("COMPANION_PIPER_MODEL", "")
    espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
    used_engine = "browser"
    warning = None
    piper_available = bool(piper_model and shutil.which(piper_bin))
    espeak_available = bool(espeak_bin)
    if engine == "piper" and not piper_available:
        warning = "Piper was explicitly selected but COMPANION_PIPER_MODEL or the Piper executable is unavailable; browser speech fallback will be used."
    elif engine == "espeak" and not espeak_available:
        warning = "eSpeak was explicitly selected but no eSpeak executable is installed; browser speech fallback will be used."
    try:
        if engine in {"piper", "auto"} and piper_available:
            subprocess.run([piper_bin, "--model", piper_model, "--output_file", str(wav_path)], input=text.encode("utf-8"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90, check=True)
            used_engine = "piper"
        elif engine in {"espeak", "auto"} and espeak_available:
            voice_name = str(voice.get("voice_id") or ("hi" if language.startswith("hi") else "en"))
            speed = max(80, min(350, int(175 * float(voice.get("speed", 1.0)))))
            pitch = max(0, min(99, int(50 * float(voice.get("pitch", 1.0)))))
            subprocess.run([espeak_bin, "-v", voice_name, "-s", str(speed), "-p", str(pitch), "-w", str(wav_path), text], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=90, check=True)
            used_engine = "espeak"
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        warning = f"Local speech engine unavailable or failed: {type(exc).__name__}"
    duration_ms = 0
    if wav_path.exists():
        try:
            with wave.open(str(wav_path), "rb") as wav:
                duration_ms = int(wav.getnframes() / wav.getframerate() * 1000)
        except wave.Error: pass
    if not duration_ms:
        duration_ms = max(800, int(len(text.split()) * 360))
    visemes, alignment_mode = _speech_visemes(text, duration_ms, language)
    return {"audio_id": file_id if wav_path.exists() else None, "audio_url": f"/api/v1/character-studio/audio/{file_id}.wav" if wav_path.exists() else None, "engine": used_engine, "language": language, "duration_ms": duration_ms, "visemes": visemes, "alignment_mode": alignment_mode, "warning": warning, "browser_speech_fallback": not wav_path.exists()}


def _scene_svg(character: dict[str, Any], line: dict[str, Any], background: str) -> str:
    avatar = _svg_avatar(character, line.get("emotion", "neutral"), line.get("gesture", "idle"), line.get("viseme", "rest"))
    # Keep the character's SVG intact and add a generated environment layer.
    key = background.lower().split("_")[0]
    color = {"classroom": "#dbeafe", "office": "#e8e5f3", "futuristic": "#17243b", "outdoor": "#d7eadb", "nature": "#d7eadb", "home": "#f3e3d8", "studio": "#e8e5f3"}.get(key, "#e8e5f3")
    decor = {
        "classroom": '<path d="M25 70H375V95H25Z" fill="#ffffff" opacity=".35"/><rect x="34" y="105" width="85" height="70" rx="5" fill="#9bb6c9" opacity=".45"/><path d="M38 115H115M38 130H105M38 145H95" stroke="#fff" stroke-width="3" opacity=".7"/>',
        "office": '<rect x="25" y="90" width="350" height="14" rx="7" fill="#fff" opacity=".35"/><rect x="40" y="110" width="75" height="95" rx="8" fill="#b9adc9" opacity=".5"/>',
        "futuristic": '<circle cx="65" cy="75" r="42" fill="#6ad9ef" opacity=".18"/><path d="M20 300H380M30 330H370" stroke="#72d9e8" stroke-width="2" opacity=".4"/>',
        "outdoor": '<circle cx="320" cy="85" r="38" fill="#ffe8a8"/><path d="M0 330Q100 270 200 330T400 320V450H0Z" fill="#9bc99d" opacity=".65"/>',
        "nature": '<circle cx="320" cy="85" r="38" fill="#ffe8a8"/><path d="M0 330Q100 270 200 330T400 320V450H0Z" fill="#9bc99d" opacity=".65"/>',
        "home": '<rect x="28" y="80" width="344" height="220" rx="16" fill="#fff" opacity=".22"/><path d="M40 300H360" stroke="#b58c72" stroke-width="8"/>',
        "studio": '<circle cx="200" cy="155" r="120" fill="#fff" opacity=".16"/><path d="M30 360H370" stroke="#fff" stroke-width="5" opacity=".3"/>',
    }.get(key, '<circle cx="200" cy="170" r="130" fill="#fff" opacity=".2"/>')
    return avatar.replace('<rect width="400" height="450" rx="28" fill="url(#bg)"/>', f'<rect width="400" height="450" rx="28" fill="{color}"/>{decor}')


def create_project(db: Session, title: str, script: str, character_ids: list[int]) -> dict[str, Any]:
    if not title.strip() or len(title) > 180: raise ValueError("Project title must be 1–180 characters")
    if len(character_ids) > 12: raise ValueError("A project can use at most 12 characters")
    if len(set(character_ids)) != len(character_ids): raise ValueError("Character IDs must be unique")
    for character_id in character_ids: get_character(db, character_id)
    parsed = parse_script(script, character_ids[0] if character_ids else None)
    parsed["project"] = title
    parsed["character_ids"] = character_ids
    speakers = list(dict.fromkeys(line["speaker"] for scene in parsed["scenes"] for line in scene["dialogue"]))
    speaker_map = {speaker: character_ids[min(index, len(character_ids) - 1)] for index, speaker in enumerate(speakers)} if character_ids else {}
    for scene in parsed["scenes"]:
        for line in scene["dialogue"]:
            if line["speaker"] in speaker_map:
                line["character_id"] = speaker_map[line["speaker"]]
    payload = {"project_uuid": str(uuid.uuid4()), "script": script, "storyboard": parsed, "speaker_map": speaker_map, "timeline": build_timeline(parsed), "character_ids": character_ids, "version": 1, "created_at": utc_now(), "updated_at": utc_now(), "render": None}
    row = Resource(resource_type="character_project", title=title, payload=payload)
    db.add(row); db.commit(); db.refresh(row)
    folder = PROJECT_DIR / str(row.id); folder.mkdir(parents=True, exist_ok=True)
    (folder / "storyboard.json").write_text(json.dumps(parsed, indent=2, ensure_ascii=False), encoding="utf-8")
    return project_view(row)


def build_timeline(storyboard: dict[str, Any]) -> dict[str, Any]:
    cursor = 0
    clips = []
    for scene in storyboard.get("scenes", []):
        for dialogue in scene.get("dialogue", []):
            duration = max(1200, int(len(dialogue.get("text", "").split()) * 360))
            clips.append({"clip_id": str(uuid.uuid4()), "scene_id": scene["scene_id"], "character_id": dialogue.get("character_id"), "speaker": dialogue["speaker"], "text": dialogue["text"], "start_ms": cursor, "end_ms": cursor + duration, "emotion": dialogue["emotion"], "gesture": dialogue["gesture"], "background": scene.get("background", "soft_classroom"), "audio_id": None})
            cursor += duration + 250
    return {"duration_ms": cursor, "clips": clips, "version": 1}


def project_view(row: Resource) -> dict[str, Any]:
    return {"id": row.id, "title": row.title, "status": row.status, **row.payload, "render_url": f"/api/v1/character-studio/projects/{row.id}/render.mp4" if row.payload.get("render") else None}


def list_projects(db: Session) -> list[dict[str, Any]]:
    rows = db.scalars(select(Resource).where(Resource.resource_type == "character_project").order_by(Resource.updated_at.desc())).all()
    return [project_view(row) for row in rows]


def get_project(db: Session, project_id: int) -> Resource:
    return _resource(db, "character_project", project_id)


def update_timeline(db: Session, project_id: int, timeline: dict[str, Any]) -> dict[str, Any]:
    row = get_project(db, project_id)
    clips = timeline.get("clips")
    if not isinstance(clips, list) or len(clips) > 250: raise ValueError("Timeline must contain at most 250 clips")
    allowed_characters = set(row.payload.get("character_ids", []))
    previous_end = 0
    if not all(isinstance(clip, dict) for clip in clips): raise ValueError("Every timeline clip must be an object")
    for clip in sorted(clips, key=lambda item: int(item.get("start_ms", -1))):
        start, end = int(clip.get("start_ms", -1)), int(clip.get("end_ms", -1))
        if start < 0 or end <= start or end - start > 600_000: raise ValueError("Timeline clip has invalid timing")
        if start < previous_end: raise ValueError("Timeline clips cannot overlap in the current renderer")
        if clip.get("emotion", "neutral") not in EMOTIONS or clip.get("gesture", "idle") not in GESTURES: raise ValueError("Unsupported emotion or gesture")
        if not str(clip.get("text", "")).strip() or len(str(clip.get("text", ""))) > 4000: raise ValueError("Timeline dialogue must contain 1–4,000 characters")
        if clip.get("character_id") is not None and int(clip["character_id"]) not in allowed_characters: raise ValueError("Timeline references a character not assigned to this project")
        if len(str(clip.get("speaker", ""))) > 80 or len(str(clip.get("scene_id", ""))) > 80: raise ValueError("Timeline speaker or scene identifier is too long")
        previous_end = end
    previous_timeline = row.payload.get("timeline", {})
    history = list(row.payload.get("timeline_versions", []))
    if previous_timeline.get("clips"):
        history.append({"saved_at": utc_now(), "timeline": previous_timeline})
    row.payload = {**row.payload, "timeline": {"clips": clips, "duration_ms": max((int(c["end_ms"]) for c in clips), default=0), "version": int(timeline.get("version", 1)) + 1}, "timeline_versions": history[-30:], "version": int(row.payload.get("version", 1)) + 1, "updated_at": utc_now(), "render": None}
    db.commit(); db.refresh(row)
    return project_view(row)


def timeline_versions(db: Session, project_id: int) -> list[dict[str, Any]]:
    row = get_project(db, project_id)
    return [{"index": index, "saved_at": item.get("saved_at"), "version": item.get("timeline", {}).get("version", 1), "clip_count": len(item.get("timeline", {}).get("clips", []))} for index, item in enumerate(row.payload.get("timeline_versions", []))]


def restore_timeline(db: Session, project_id: int, version_index: int) -> dict[str, Any]:
    row = get_project(db, project_id)
    history = list(row.payload.get("timeline_versions", []))
    if version_index < 0 or version_index >= len(history): raise ValueError("Timeline version not found")
    current = row.payload.get("timeline", {})
    selected = history.pop(version_index).get("timeline", {})
    history.append({"saved_at": utc_now(), "timeline": current})
    row.payload = {**row.payload, "timeline": {**selected, "version": int(current.get("version", 1)) + 1}, "timeline_versions": history[-30:], "version": int(row.payload.get("version", 1)) + 1, "updated_at": utc_now(), "render": None}
    db.commit(); db.refresh(row)
    return project_view(row)


def _render_project_portrait(db: Session, project_id: int, width: int = 1920, height: int = 1080, fps: int = 25) -> dict[str, Any]:
    """Render a 1080p MP4 with per-speaker portraits, estimated viseme frames and subtitles."""
    row = get_project(db, project_id)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("FFmpeg is not installed. Install FFmpeg and retry rendering.")
    try:
        import cairosvg
    except ImportError as exc:
        raise RuntimeError("CairoSVG is required for MP4 rendering. Install cairosvg in the backend environment.") from exc
    if width < 256 or height < 256 or width > 3840 or height > 3840 or width % 2 or height % 2:
        raise ValueError("Render dimensions must be even numbers between 256 and 3840 pixels")
    if fps not in {24, 25, 30, 50, 60}: raise ValueError("FPS must be one of 24, 25, 30, 50 or 60")
    clips = row.payload.get("timeline", {}).get("clips", [])
    if not clips: raise ValueError("Project timeline has no dialogue clips")
    if len(clips) > 100 or sum(len(str(clip.get("text", ""))) for clip in clips) > 30000:
        raise ValueError("Video rendering is limited to 100 dialogue clips and 30,000 characters per render")
    estimated_seconds = sum(max(1, len(str(clip.get("text", "")).split())) * 0.36 for clip in clips) + len(clips) * 0.25
    if estimated_seconds > 300: raise ValueError("A single video render is limited to approximately five minutes")
    project_folder = PROJECT_DIR / str(row.id); project_folder.mkdir(parents=True, exist_ok=True)
    frame_folder = project_folder / "frames"
    frame_folder.mkdir(parents=True, exist_ok=True)
    audio_paths: list[Path] = []
    subtitle_lines: list[tuple[int, int, str]] = []
    frame_entries: list[tuple[Path, float]] = []
    audio_cursor = 0
    frame_index = 0
    for clip_index, clip in enumerate(clips):
        character_id = clip.get("character_id")
        if character_id:
            character_row = get_character(db, int(character_id))
            character_data = character_row.payload
        else:
            ids = row.payload.get("character_ids", [])
            character_data = get_character(db, int(ids[0])).payload if ids else _character_payload({"name": "Companion"})
        speech = synthesize_speech(clip["text"], character_data)
        if not speech.get("audio_id"):
            raise RuntimeError("No local TTS audio was generated. Install eSpeak NG or configure Piper; browser speech cannot be embedded into MP4.")
        audio_path = AUDIO_DIR / f"{speech['audio_id']}.wav"
        audio_paths.append(audio_path)
        duration = max(1, int(speech["duration_ms"]))
        subtitle_lines.append((audio_cursor, audio_cursor + duration, clip["text"]))
        cues = speech.get("visemes") or [{"at_ms": 0, "duration_ms": duration, "viseme": "rest"}]
        # Sample the viseme track at the requested frame rate to bound render work.
        frame_step_ms = max(1, round(1000 / fps))
        cue_index = 0
        for frame_time in range(0, duration, frame_step_ms):
            while cue_index + 1 < len(cues) and int(cues[cue_index + 1].get("at_ms", 0)) <= frame_time:
                cue_index += 1
            cue = cues[cue_index] if cues else {"viseme": "rest"}
            svg = _scene_svg(character_data, {**clip, "viseme": cue.get("viseme", "rest")}, clip.get("background", "soft_classroom"))
            png_path = frame_folder / f"frame_{frame_index:06d}.png"
            cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=str(png_path), output_width=1280, output_height=720)
            frame_entries.append((png_path, frame_step_ms / 1000.0))
            frame_index += 1
        audio_cursor += duration
        if audio_cursor > 300_000: raise ValueError("Rendered speech duration exceeds the five-minute cap")
        # Insert a small visual/audio pause between spoken segments.
        if clip_index < len(clips) - 1:
            silence_path = project_folder / "silence_250ms.wav"
            if not silence_path.exists():
                with wave.open(str(silence_path), "wb") as silence:
                    silence.setnchannels(1); silence.setsampwidth(2); silence.setframerate(22050)
                    silence.writeframes(b"\x00\x00" * int(22050 * 0.25))
            audio_paths.append(silence_path)
            rest_svg = _scene_svg(character_data, {"emotion": "neutral", "gesture": "idle", "viseme": "rest"}, clip.get("background", "soft_classroom"))
            rest_png = frame_folder / f"frame_{frame_index:06d}.png"
            cairosvg.svg2png(bytestring=rest_svg.encode("utf-8"), write_to=str(rest_png), output_width=1280, output_height=720)
            frame_entries.append((rest_png, 0.25)); frame_index += 1
            audio_cursor += 250
    concat_audio = project_folder / "audio_concat.txt"
    concat_audio.write_text("\n".join(f"file '{path.as_posix()}'" for path in audio_paths), encoding="utf-8")
    audio_out = project_folder / "dialogue.wav"
    subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_audio), "-ac", "1", "-ar", "22050", str(audio_out)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180, check=True)
    frames_manifest = project_folder / "frames_concat.txt"
    manifest = []
    for path, duration in frame_entries:
        manifest.append(f"file '{path.as_posix()}'\nduration {duration:.4f}")
    if frame_entries: manifest.append(f"file '{frame_entries[-1][0].as_posix()}'")
    frames_manifest.write_text("\n".join(manifest), encoding="utf-8")
    srt = project_folder / "subtitles.srt"
    def stamp(ms: int) -> str:
        h, rem = divmod(ms, 3_600_000); m, rem = divmod(rem, 60_000); sec, milli = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{milli:03d}"
    srt.write_text("\n\n".join(f"{i+1}\n{stamp(start)} --> {stamp(end)}\n{text}" for i, (start, end, text) in enumerate(subtitle_lines)), encoding="utf-8")
    output = RENDER_DIR / f"project_{row.id}_{uuid.uuid4().hex[:8]}.mp4"
    audio_duration = max(1, audio_cursor / 1000)
    subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(frames_manifest), "-i", str(audio_out), "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,format=yuv420p", "-r", str(fps), "-t", str(audio_duration), "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", str(output)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=600, check=True)
    row.payload = {**row.payload, "render": {"file": str(output), "created_at": utc_now(), "duration_ms": int(audio_duration * 1000), "subtitle_file": str(srt), "audio_file": str(audio_out), "width": width, "height": height, "fps": fps, "frames": frame_index, "render_mode": "viseme-frame-sequence"}, "updated_at": utc_now()}
    row.status = "rendered"; db.commit(); db.refresh(row)
    return {"project_id": row.id, "status": "rendered", "video_url": f"/api/v1/character-studio/projects/{row.id}/render.mp4", "subtitle_url": f"/api/v1/character-studio/projects/{row.id}/subtitles.srt", "duration_ms": int(audio_duration * 1000), "resolution": f"{width}x{height}", "fps": fps, "frames": frame_index}


def file_for_project(row: Resource, kind: str) -> Path:
    render = row.payload.get("render") or {}
    key = "file" if kind == "render" else "subtitle_file"
    path = Path(str(render.get(key, ""))).resolve()
    root = (RENDER_DIR if kind == "render" else PROJECT_DIR).resolve()
    if not path.is_relative_to(root) or not path.is_file(): raise FileNotFoundError("Requested project asset is unavailable")
    return path


def project_audio_file(row: Resource) -> Path:
    path = Path(str((row.payload.get("render") or {}).get("audio_file", ""))).resolve()
    root = PROJECT_DIR.resolve()
    if not path.is_relative_to(root) or not path.is_file(): raise FileNotFoundError("Project audio is unavailable")
    return path


def capability_report() -> dict[str, Any]:
    return {
        "local_first": True,
        "character_profiles": True,
        "procedural_svg_generation": True,
        "diffusers": bool(os.getenv("COMPANION_DIFFUSION_MODEL")),
        "piper": bool(os.getenv("COMPANION_PIPER_MODEL") and shutil.which(os.getenv("COMPANION_PIPER_BIN", "piper"))),
        "espeak": bool(shutil.which("espeak-ng") or shutil.which("espeak")),
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "cairosvg": _has_cairosvg(),
        "blender": bool(shutil.which(os.getenv("BLENDER_BIN", "blender")) or (Path(os.getenv("BLENDER_BIN", "blender")).is_file())),
        "phonemizer": _has_phonemizer(),
        "forced_alignment": bool(shutil.which(os.getenv("COMPANION_MFA_BIN", "mfa")) and os.getenv("COMPANION_MFA_DICTIONARY") and os.getenv("COMPANION_MFA_ACOUSTIC_MODEL")),
        "notes": ["When configured, Montreal Forced Aligner produces phone-level audio intervals; otherwise phonemizer/grapheme viseme cues are estimates.", "Diffusion weights, TTS voice files, Blender and FFmpeg are user-supplied local runtimes.", "GLB export includes the starter rig, facial shape keys and named gesture actions. Default MP4 rendering uses Blender for rigged 3D body/face animation per speaker; portrait rendering is an explicit 2D fallback."],
    }


def _has_cairosvg() -> bool:
    """Return availability without letting missing native Cairo DLLs break startup."""
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        # On Windows CairoSVG may be installed while its native Cairo DLL is absent.
        return False
    return True


def _has_phonemizer() -> bool:
    try: import phonemizer  # noqa: F401
    except ImportError: return False
    return True



def _ffconcat_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "'\\''")


def render_project_3d(db: Session, project_id: int, width: int = 1920, height: int = 1080, fps: int = 25) -> dict[str, Any]:
    """Render a complete multi-speaker timeline through Blender's rigged 3D scene."""
    row = get_project(db, project_id)
    if width < 256 or height < 256 or width > 3840 or height > 3840 or width % 2 or height % 2:
        raise ValueError("Render dimensions must be even numbers between 256 and 3840 pixels")
    if fps not in {24,25,30,50,60}: raise ValueError("FPS must be one of 24, 25, 30, 50 or 60")
    blender_setting = os.getenv("BLENDER_BIN", "blender")
    blender = shutil.which(blender_setting) or (blender_setting if Path(blender_setting).is_file() else None)
    ffmpeg = shutil.which("ffmpeg")
    if not blender: raise RuntimeError("Blender is required for 3D video rendering. Install Blender or set BLENDER_BIN.")
    if not ffmpeg: raise RuntimeError("FFmpeg is required for video and audio assembly.")
    clips = row.payload.get("timeline", {}).get("clips", [])
    if not clips: raise ValueError("Project timeline has no dialogue clips")
    if len(clips) > 100 or sum(len(str(clip.get("text", ""))) for clip in clips) > 30000:
        raise ValueError("Video rendering is limited to 100 dialogue clips and 30,000 characters per render")
    estimated_seconds = sum(max(1, len(str(clip.get("text", "")).split())) * 0.36 for clip in clips) + len(clips) * 0.25
    if estimated_seconds > 300: raise ValueError("A single video render is limited to approximately five minutes")

    project_folder = PROJECT_DIR / str(row.id)
    project_folder.mkdir(parents=True, exist_ok=True)
    blender_scripts = BACKEND_ROOT.parent / "assets" / "blender"
    build_script = blender_scripts / "create_companion.py"
    render_script = blender_scripts / "render_character_timeline.py"
    if not build_script.is_file() or not render_script.is_file(): raise RuntimeError("Blender companion generation/render scripts are missing")

    project_character_ids = [int(value) for value in row.payload.get("character_ids", [])]
    default_character = _character_payload({"name":"Companion"})
    grouped: dict[int, list[dict[str, Any]]] = {}
    character_profiles: dict[int, dict[str, Any]] = {}
    audio_paths: list[Path] = []
    subtitle_lines: list[tuple[int, int, str]] = []
    clip_durations: dict[int, int] = {}
    audio_cursor = 0
    for clip_index, clip in enumerate(clips):
        character_id = int(clip["character_id"]) if clip.get("character_id") is not None else (project_character_ids[0] if project_character_ids else 0)
        if character_id not in character_profiles:
            if character_id:
                character_row = get_character(db, character_id)
                character_profiles[character_id] = {"id":character_id, **character_row.payload}
            else:
                character_profiles[0] = default_character
        speech = synthesize_speech(str(clip["text"]), character_profiles[character_id])
        if not speech.get("audio_id"):
            raise RuntimeError("3D video rendering requires local TTS audio. Install eSpeak NG or configure Piper; browser speech cannot be embedded in MP4.")
        audio_path = AUDIO_DIR / f"{speech['audio_id']}.wav"
        if not audio_path.is_file(): raise RuntimeError("The local speech engine did not produce an audio file")
        normalized_dir=project_folder/"normalized_audio";normalized_dir.mkdir(parents=True,exist_ok=True)
        normalized_audio=normalized_dir/f"clip_{clip_index:04d}.wav"
        try:
            subprocess.run([ffmpeg,"-y","-i",str(audio_path),"-ac","1","-ar","22050","-c:a","pcm_s16le",str(normalized_audio)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=90,check=True)
        except subprocess.CalledProcessError as exc:
            detail=exc.stderr.decode("utf-8",errors="replace") if isinstance(exc.stderr,bytes) else str(exc.stderr or exc)
            raise RuntimeError(f"FFmpeg could not normalize dialogue audio: {detail[-1500:]}") from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Dialogue audio normalization exceeded its time limit") from exc
        audio_paths.append(normalized_audio)
        duration = max(1, int(speech["duration_ms"]))
        clip_durations[clip_index] = duration
        subtitle_lines.append((audio_cursor, audio_cursor + duration, str(clip["text"])))
        grouped.setdefault(character_id, []).append({"index":clip_index,"duration_ms":duration,"visemes":speech.get("visemes",[]),"emotion":clip.get("emotion","neutral"),"gesture":clip.get("gesture","idle"),"background":clip.get("background","soft_classroom")})
        audio_cursor += duration
        if audio_cursor > 300_000: raise ValueError("Rendered speech duration exceeds the five-minute cap")
        if clip_index < len(clips)-1:
            silence_path = project_folder / "silence_250ms.wav"
            if not silence_path.exists():
                with wave.open(str(silence_path), "wb") as silence:
                    silence.setnchannels(1); silence.setsampwidth(2); silence.setframerate(22050)
                    silence.writeframes(b"\x00\x00" * int(22050 * 0.25))
            audio_paths.append(silence_path)
            audio_cursor += 250
            if audio_cursor > 300_000: raise ValueError("Rendered timeline including pauses exceeds the five-minute cap")

    frames_by_clip: dict[int, list[Path]] = {}
    for character_id, character_clips in grouped.items():
        profile = character_profiles[character_id]
        character_folder = CHARACTER_DIR / str(character_id if character_id else f"project-{row.id}-default")
        character_folder.mkdir(parents=True, exist_ok=True)
        profile_path = character_folder / "render_profile.json"
        glb_path = character_folder / "companion.glb"
        blend_path = character_folder / "companion.blend"
        profile_path.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
        build_command = [str(blender), "--background", "--python-exit-code", "1", "--python", str(build_script), "--", "--profile", str(profile_path), "--output", str(glb_path)]
        try:
            build_result = subprocess.run(build_command, capture_output=True, text=True, timeout=240, check=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Blender character build failed: {(exc.stderr or exc.stdout or str(exc))[-3000:]}") from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Blender character generation exceeded its four-minute limit") from exc
        if not blend_path.is_file(): raise RuntimeError("Blender did not create the rigged .blend source file")
        clips_json = character_folder / f"project_{row.id}_clips.json"
        clips_json.write_text(json.dumps(character_clips, ensure_ascii=False), encoding="utf-8")
        output_dir = project_folder / "3d_frames" / str(character_id if character_id else "default")
        output_dir.mkdir(parents=True, exist_ok=True)
        render_command = [str(blender), "--background", "--python-exit-code", "1", "--python", str(render_script), "--", "--blend", str(blend_path), "--clips", str(clips_json), "--output-dir", str(output_dir), "--width", str(width), "--height", str(height), "--fps", str(fps)]
        try:
            subprocess.run(render_command, capture_output=True, text=True, timeout=600, check=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"Blender 3D animation render failed: {(exc.stderr or exc.stdout or str(exc))[-3000:]}") from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Blender 3D animation render exceeded its ten-minute limit") from exc
        for clip in character_clips:
            index = int(clip["index"])
            frame_count = max(1, math.ceil(int(clip["duration_ms"]) * fps / 1000))
            clip_dir = output_dir / f"clip_{index:04d}"
            frames = [clip_dir / f"frame_{frame:06d}.png" for frame in range(frame_count)]
            if not all(path.is_file() for path in frames): raise RuntimeError(f"Blender output is incomplete for dialogue clip {index+1}")
            frames_by_clip[index] = frames

    frame_manifest = project_folder / "3d_frames_concat.txt"
    frame_entries: list[tuple[Path, float]] = []
    for index in range(len(clips)):
        frames = frames_by_clip.get(index)
        if not frames: raise RuntimeError(f"No 3D frame sequence was produced for clip {index+1}")
        frame_entries.extend((path, 1.0 / fps) for path in frames)
        if index < len(clips)-1:
            frame_entries.append((frames[-1], 0.25))
    manifest_lines = []
    for path, duration in frame_entries:
        manifest_lines.append(f"file '{_ffconcat_path(path)}'")
        manifest_lines.append(f"duration {duration:.8f}")
    if frame_entries: manifest_lines.append(f"file '{_ffconcat_path(frame_entries[-1][0])}'")
    frame_manifest.write_text("\n".join(manifest_lines), encoding="utf-8")

    audio_manifest = project_folder / "audio_concat.txt"
    audio_manifest.write_text("\n".join(f"file '{_ffconcat_path(path)}'" for path in audio_paths), encoding="utf-8")
    audio_out = project_folder / "dialogue.wav"
    video_silent = project_folder / "video_silent.mp4"
    output = RENDER_DIR / f"project_{row.id}.mp4"
    try:
        subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(audio_manifest),"-ac","1","-ar","22050","-c:a","pcm_s16le",str(audio_out)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180,check=True)
        subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(frame_manifest),"-vsync","vfr","-r",str(fps),"-c:v","libx264","-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-an",str(video_silent)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=300,check=True)
        subprocess.run([ffmpeg,"-y","-i",str(video_silent),"-i",str(audio_out),"-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",str(output)],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180,check=True)
    except subprocess.CalledProcessError as exc:
        detail=exc.stderr.decode("utf-8",errors="replace") if isinstance(exc.stderr,bytes) else str(exc.stderr or exc)
        raise RuntimeError(f"FFmpeg assembly failed: {detail[-2500:]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("FFmpeg assembly exceeded its execution time limit") from exc

    srt_path = project_folder / "subtitles.srt"
    def srt_time(ms: int) -> str:
        hours, rem = divmod(ms, 3_600_000); minutes, rem = divmod(rem, 60_000); seconds, millis = divmod(rem, 1000)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"
    srt_path.write_text("\n\n".join(f"{i+1}\n{srt_time(start)} --> {srt_time(end)}\n{text}" for i,(start,end,text) in enumerate(subtitle_lines)), encoding="utf-8")
    render = {"video":str(output),"audio":str(audio_out),"subtitles":str(srt_path),"resolution":f"{width}x{height}","fps":fps,"duration_ms":audio_cursor,"render_mode":"blender_3d","character_count":len(grouped),"frame_count":sum(len(paths) for paths in frames_by_clip.values())}
    row.payload = {**row.payload,"status":"rendered","render":render,"updated_at":utc_now()}
    row.status = "rendered"
    db.commit(); db.refresh(row)
    return {"project":project_view(row),"render_url":f"/api/v1/character-studio/projects/{row.id}/render.mp4","audio_url":f"/api/v1/character-studio/projects/{row.id}/audio.wav","subtitle_url":f"/api/v1/character-studio/projects/{row.id}/subtitles.srt","resolution":render["resolution"],"duration_ms":audio_cursor,"render_mode":"blender_3d","character_count":len(grouped),"frame_count":render["frame_count"]}


def render_project(db: Session, project_id: int, width: int = 1920, height: int = 1080, fps: int = 25, render_mode: str = "3d") -> dict[str, Any]:
    """Render using the rigged 3D pipeline by default; portrait renderer remains an explicit fallback."""
    if render_mode == "3d": return render_project_3d(db, project_id, width, height, fps)
    if render_mode == "portrait": return _render_project_portrait(db, project_id, width, height, fps)
    raise ValueError("Render mode must be '3d' or 'portrait'")


def run_render_job(job_id: int, owner_id: str) -> None:
    """Execute a persisted media job and checkpoint terminal state for recovery."""
    from app.db import SessionLocal
    from app.models import Resource as ResourceModel
    with SessionLocal() as db:
        # Preserve the initiating learner's isolation context in this worker.
        db.info["principal_id"] = owner_id
        job = db.get(ResourceModel, job_id)
        if not job or job.resource_type != "media_job" or job.status not in {"queued", "retrying"}:
            return
        payload = dict(job.payload)
        job.status = "running"
        job.payload = {**payload, "started_at": utc_now(), "attempt": int(payload.get("attempt", 0)) + 1}
        db.commit()
        try:
            result = render_project(db, int(payload["project_id"]), int(payload["width"]), int(payload["height"]), int(payload["fps"]), str(payload["render_mode"]))
            db.refresh(job)
            job.status = "completed"
            job.payload = {**job.payload, "completed_at": utc_now(), "result": result}
            db.commit()
        except Exception as exc:
            db.rollback()
            failed = db.get(ResourceModel, job_id)
            if failed and failed.resource_type == "media_job":
                failed.status = "failed"
                failed.payload = {**failed.payload, "failed_at": utc_now(), "error_type": type(exc).__name__, "error_message": str(exc)[:1200]}
                db.commit()


def recover_interrupted_render_jobs(db: Session, *, now: datetime | None = None,
                                    lease_timeout: timedelta = timedelta(hours=6)) -> int:
    """Recover only render jobs whose persisted worker lease is demonstrably stale.

    Rolling deployments may start another app instance while a render is active.
    Missing or malformed lease timestamps fail closed and require manual inspection.
    """
    current = now or datetime.now(timezone.utc)
    rows = db.scalars(select(Resource).where(
        Resource.resource_type == "media_job", Resource.status == "running"
    )).all()
    recovered = 0
    for row in rows:
        try:
            started = datetime.fromisoformat(str((row.payload or {}).get("started_at", "")).replace("Z", "+00:00"))
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            age = current - started.astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
        if age < lease_timeout:
            continue
        row.status = "failed"
        row.payload = {**row.payload, "recovered_at": current.isoformat(), "error_type": "WorkerLeaseExpired",
                       "error_message": "The render worker lease expired; inspect partial artifacts before retrying."}
        recovered += 1
    if recovered:
        db.commit()
    return recovered
