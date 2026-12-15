"""HTTP API for the local-first Character Studio."""
from __future__ import annotations
import io
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any, Literal
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.security import require_local_access
from app.models import Resource
from . import service

router = APIRouter(prefix="/api/v1/character-studio", tags=["Character Studio"])

class CharacterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="A friendly learning companion", max_length=2000)
    style: str = "anime"
    presentation: str = "feminine"
    age_appearance: str = "adult"
    hair: str = "long midnight-blue"
    eyes: str = "violet"
    outfit: str = "lavender tutor outfit"
    palette: list[str] = Field(default_factory=lambda: ["#b9a6e8", "#d9c9f4", "#f4eafc"], max_length=8)
    personality: str = "friendly_tutor"
    language: str = "en-IN"
    voice: dict[str, Any] = Field(default_factory=lambda: {"engine": "auto", "pitch": 1.0, "speed": 1.0})
    knowledge_role: str = "general tutor"
    gesture_preferences: list[str] = Field(default_factory=lambda: ["wave", "presenting", "point"])
    expression_preferences: list[str] = Field(default_factory=lambda: ["friendly", "happy", "thinking"])

class CharacterUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    description: str | None = Field(default=None, max_length=2000)
    style: str | None = None
    presentation: str | None = None
    age_appearance: str | None = None
    hair: str | None = None
    eyes: str | None = None
    outfit: str | None = None
    palette: list[str] | None = Field(default=None, max_length=8)
    personality: str | None = None
    language: str | None = None
    voice: dict[str, Any] | None = None
    knowledge_role: str | None = None
    gesture_preferences: list[str] | None = None
    expression_preferences: list[str] | None = None

class GenerateImageRequest(BaseModel):
    prompt: str = Field(default="", max_length=2000)
    reference_asset: str | None = Field(default=None, max_length=200)

class ScriptProjectRequest(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    script: str = Field(min_length=1, max_length=100000)
    character_ids: list[int] = Field(default_factory=list, max_length=12)

class SpeechRequest(BaseModel):
    character_id: int
    text: str = Field(min_length=1, max_length=12000)
    language: str | None = Field(default=None, max_length=20)

class TimelineRequest(BaseModel):
    timeline: dict[str, Any]

class RenderRequest(BaseModel):
    width: int = Field(default=1920, ge=256, le=3840)
    height: int = Field(default=1080, ge=256, le=3840)
    fps: int = Field(default=25, ge=24, le=60)
    render_mode: Literal["3d", "portrait"] = "3d"

class TutorRequest(BaseModel):
    character_id: int
    message: str = Field(min_length=1, max_length=12000)
    conversation_id: int | None = None
    speak: bool = True

@router.get("/capabilities")
def capabilities(_=Depends(require_local_access)):
    return service.capability_report()

@router.get("/characters")
def characters(db: Session = Depends(get_db), _=Depends(require_local_access)):
    return service.list_characters(db)

@router.post("/characters")
def character_create(body: CharacterCreate, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.create_character(db, body.model_dump())
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/characters/{character_id}")
def character_detail(character_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.character_view(service.get_character(db, character_id))
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.patch("/characters/{character_id}")
def character_update(character_id: int, body: CharacterUpdate, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.update_character(db, character_id, body.model_dump(exclude_unset=True))
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/characters/{character_id}/versions")
def character_versions(character_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.character_versions(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.post("/characters/{character_id}/versions/restore/{version_index}")
def character_version_restore(character_id: int, version_index: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.restore_character_version(db, character_id, version_index)
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.get("/characters/{character_id}/portrait.svg")
def character_portrait(character_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    folder = service.CHARACTER_DIR / str(character_id)
    generated = folder / "generated.png"
    path = generated if generated.is_file() else folder / "portrait.svg"
    if not path.is_file(): path.write_text(service._svg_avatar(row.payload), encoding="utf-8")
    media_type = "image/png" if path.suffix == ".png" else "image/svg+xml"
    return FileResponse(path, media_type=media_type, filename=f"character-{character_id}{path.suffix}")

@router.post("/characters/{character_id}/references")
async def upload_reference(character_id: int, file: UploadFile = File(...), db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}: raise HTTPException(415, "Reference must be PNG, JPEG or WebP")
    raw = await file.read(12 * 1024 * 1024 + 1)
    if not raw or len(raw) > 12 * 1024 * 1024: raise HTTPException(413, "Reference image must be at most 12 MB")
    signatures = {"image/png": raw.startswith(b"\x89PNG\r\n\x1a\n"), "image/jpeg": raw.startswith(b"\xff\xd8\xff"), "image/webp": raw.startswith(b"RIFF") and raw[8:12] == b"WEBP"}
    if not signatures.get(file.content_type, False): raise HTTPException(415, "Uploaded bytes do not match the declared image type")
    try:
        from PIL import Image
        with Image.open(io.BytesIO(raw)) as image:
            width, height = image.size
            if width < 1 or height < 1 or width > 8192 or height > 8192 or width * height > 40_000_000:
                raise HTTPException(413, "Reference image dimensions exceed the 8192px / 40-megapixel limit")
            image.verify()
    except ImportError:
        pass  # Pillow is optional for basic uploads; install the Character Studio extras for decode verification.
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(415, "Uploaded file is not a valid decodable image") from exc
    ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}[file.content_type]
    folder = service.CHARACTER_DIR / str(character_id) / "references"; folder.mkdir(parents=True, exist_ok=True)
    asset_name = f"{uuid.uuid4().hex}{ext}"; target = folder / asset_name; target.write_bytes(raw)
    refs = list(row.payload.get("reference_assets", [])); refs.append(asset_name)
    row.payload = {**row.payload, "reference_assets": refs[-20:], "updated_at": service.utc_now()}; db.commit()
    return {"asset": asset_name, "reference_count": len(refs[-20:]), "bytes": len(raw)}

@router.post("/characters/{character_id}/sheets/{kind}")
def character_sheet_generate(character_id: int, kind: Literal["expressions", "poses"], db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    try:
        result = service.generate_character_sheet({"id":row.id, **row.payload}, kind)
        sheets = dict(row.payload.get("sheets", {})); sheets[kind] = {"generated_at":service.utc_now(),"variants":result["variants"],"mode":result["mode"]}
        row.payload = {**row.payload, "sheets": sheets, "updated_at":service.utc_now()}
        db.commit()
        return {"character_id":character_id, **result}
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/characters/{character_id}/sheets/{kind}.svg")
def character_sheet_get(character_id: int, kind: Literal["expressions", "poses"], db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    path = service.CHARACTER_DIR / str(character_id) / "sheets" / f"{kind}.svg"
    if not path.is_file(): raise HTTPException(404, "Character sheet has not been generated yet")
    return FileResponse(path, media_type="image/svg+xml", filename=f"character-{character_id}-{kind}.svg")

@router.post("/characters/{character_id}/generate")
def character_generate(character_id: int, body: GenerateImageRequest, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    reference = None
    if body.reference_asset:
        safe_name = Path(body.reference_asset).name
        reference = service.CHARACTER_DIR / str(character_id) / "references" / safe_name
        if not reference.is_file(): raise HTTPException(404, "Reference asset not found")
    result = service.generate_character_image({"id": row.id, **row.payload}, body.prompt, str(reference) if reference else None)
    history = list(row.payload.get("generation_history", []))
    history.append({"generated_at":service.utc_now(),"mode":result.get("mode"),"prompt":body.prompt[:500],"reference_asset":body.reference_asset,"seed":result.get("seed"),"warning":result.get("warning")})
    row.payload = {**row.payload,"generation_history":history[-30:],"last_generated_at":service.utc_now(),"updated_at":service.utc_now()}
    db.commit()
    return {"character_id": character_id, **result}

@router.post("/characters/{character_id}/export/glb")
def character_export_glb(character_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    blender = os.getenv("BLENDER_BIN", "blender")
    executable = shutil.which(blender) or (blender if Path(blender).is_file() else None)
    if not executable: raise HTTPException(503, "Blender is not installed or BLENDER_BIN is not configured.")
    project_root = Path(__file__).resolve().parents[3]
    script = project_root / "assets" / "blender" / "create_companion.py"
    folder = service.CHARACTER_DIR / str(character_id) / "3d"
    folder.mkdir(parents=True, exist_ok=True)
    profile_path = folder / "profile.json"
    profile_path.write_text(json.dumps(row.payload, ensure_ascii=False, indent=2), encoding="utf-8")
    output = folder / "character.glb"
    try:
        subprocess.run([str(executable), "--background", "--python", str(script), "--", "--output", str(output), "--profile", str(profile_path)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600, check=True, text=True)
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "Blender export exceeded the 10-minute limit.")
    except subprocess.CalledProcessError as exc:
        raise HTTPException(500, f"Blender export failed: {exc.stderr[-2000:] if exc.stderr else 'unknown error'}")
    if not output.is_file(): raise HTTPException(500, "Blender completed without producing a GLB file.")
    return {"character_id": character_id, "status": "exported", "bytes": output.stat().st_size,
            "glb_url": f"/api/v1/character-studio/characters/{character_id}/character.glb",
            "blend_artifact_available": output.with_suffix(".blend").is_file()}

@router.get("/characters/{character_id}/character.glb")
def character_glb(character_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: service.get_character(db, character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    path = service.CHARACTER_DIR / str(character_id) / "3d" / "character.glb"
    if not path.is_file(): raise HTTPException(404, "GLB has not been generated yet.")
    return FileResponse(path, media_type="model/gltf-binary", filename=f"character-{character_id}.glb")

@router.post("/scripts/parse")
def script_parse(body: ScriptProjectRequest, _=Depends(require_local_access)):
    try: return service.parse_script(body.script, body.character_ids[0] if body.character_ids else None)
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/projects")
def projects(db: Session = Depends(get_db), _=Depends(require_local_access)):
    return service.list_projects(db)

@router.post("/projects")
def project_create(body: ScriptProjectRequest, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.create_project(db, body.title, body.script, body.character_ids)
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/projects/{project_id}")
def project_detail(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.project_view(service.get_project(db, project_id))
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.patch("/projects/{project_id}/timeline")
def timeline_update(project_id: int, body: TimelineRequest, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.update_timeline(db, project_id, body.timeline)
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/projects/{project_id}/timeline.json")
def timeline_get(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.get_project(db, project_id).payload.get("timeline", {})
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.get("/projects/{project_id}/timeline/versions")
def timeline_versions(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.timeline_versions(db, project_id)
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.post("/projects/{project_id}/timeline/restore/{version_index}")
def timeline_restore(project_id: int, version_index: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.restore_timeline(db, project_id, version_index)
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.post("/projects/{project_id}/render/jobs")
def create_render_job(project_id: int, background_tasks: BackgroundTasks, body: RenderRequest = RenderRequest(), db: Session = Depends(get_db), principal=Depends(require_local_access)):
    try: service.get_project(db, project_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    job = Resource(resource_type="media_job", title=f"Render project {project_id}", status="queued", payload={"job_type":"character_video_render","project_id":project_id,"width":body.width,"height":body.height,"fps":body.fps,"render_mode":body.render_mode,"attempt":0,"created_at":service.utc_now()})
    db.add(job); db.commit(); db.refresh(job)
    background_tasks.add_task(service.run_render_job, job.id, principal["user_id"])
    return {"job_id":job.id,"project_id":project_id,"status":job.status,"status_url":f"/api/v1/character-studio/render/jobs/{job.id}"}

@router.get("/projects/{project_id}/render/jobs")
def project_render_jobs(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: service.get_project(db, project_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    rows = db.query(Resource).filter(Resource.resource_type == "media_job").order_by(Resource.created_at.desc()).limit(100).all()
    return [{"job_id":row.id,"status":row.status,**row.payload} for row in rows if row.payload.get("project_id") == project_id]

@router.get("/render/jobs/{job_id}")
def render_job_detail(job_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    row = db.get(Resource, job_id)
    if not row or row.resource_type != "media_job": raise HTTPException(404, "Render job not found")
    return {"job_id":row.id,"status":row.status,**row.payload}

@router.post("/render/jobs/{job_id}/retry")
def retry_render_job(job_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = db.get(Resource, job_id)
    if not row or row.resource_type != "media_job": raise HTTPException(404, "Render job not found")
    if row.status != "failed": raise HTTPException(409, "Only failed render jobs can be retried")
    row.status = "retrying"; row.payload = {**row.payload, "retry_requested_at":service.utc_now()}
    db.commit()
    background_tasks.add_task(service.run_render_job, row.id, principal["user_id"])
    return {"job_id":row.id,"status":row.status}

@router.post("/projects/{project_id}/render")
def project_render(project_id: int, body: RenderRequest = RenderRequest(), db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: return service.render_project(db, project_id, body.width, body.height, body.fps, body.render_mode)
    except ValueError as exc: raise HTTPException(422, str(exc))
    except RuntimeError as exc: raise HTTPException(503, str(exc))
    except FileNotFoundError as exc: raise HTTPException(404, str(exc))
    except subprocess.TimeoutExpired: raise HTTPException(504, "Video rendering exceeded the execution time limit.")
    except subprocess.CalledProcessError as exc: raise HTTPException(502, f"FFmpeg rendering failed: {(exc.stderr or b'').decode(errors='replace')[-1500:]}")

@router.get("/projects/{project_id}/render.mp4")
def project_video(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_project(db, project_id); path = service.file_for_project(row, "render")
    except (ValueError, FileNotFoundError) as exc: raise HTTPException(404, str(exc))
    return FileResponse(path, media_type="video/mp4", filename=f"character-project-{project_id}.mp4")

@router.get("/projects/{project_id}/subtitles.srt")
def project_subtitles(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_project(db, project_id); path = service.file_for_project(row, "subtitle")
    except (ValueError, FileNotFoundError) as exc: raise HTTPException(404, str(exc))
    return FileResponse(path, media_type="application/x-subrip", filename=f"character-project-{project_id}.srt")

@router.get("/projects/{project_id}/audio.wav")
def project_audio(project_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    try: row = service.get_project(db, project_id); path = service.project_audio_file(row)
    except (ValueError, FileNotFoundError) as exc: raise HTTPException(404, str(exc))
    return FileResponse(path, media_type="audio/wav", filename=f"character-project-{project_id}.wav")

@router.post("/avatar/speak")
def avatar_speak(body: SpeechRequest, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    try: character = service.get_character(db, body.character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    try:
        result = service.synthesize_speech(body.text, character.payload, body.language)
        if result.get("audio_id"):
            db.add(Resource(resource_type="character_asset", title=result["audio_id"],
                            payload={"asset_type": "audio", "character_id": body.character_id,
                                     "created_at": service.utc_now()}))
            db.commit()
        return {"character_id": body.character_id, **result}
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/audio/alignment/{alignment_id}.wav")
def alignment_audio_get(alignment_id: str, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if not uuid_pattern(alignment_id):
        raise HTTPException(400, "Invalid alignment ID")
    asset = db.scalar(select(Resource).where(
        Resource.resource_type == "character_asset", Resource.title == alignment_id,
    ))
    if not asset or asset.payload.get("asset_type") != "alignment":
        raise HTTPException(404, "Alignment asset not found")
    path = service.AUDIO_DIR / f"alignment_{alignment_id}" / "input.wav"
    if not path.is_file():
        raise HTTPException(404, "Alignment audio not found")
    return FileResponse(path, media_type="audio/wav", filename=f"alignment-{alignment_id}.wav")


@router.get("/audio/{audio_id}.wav")
def audio_get(audio_id: str, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if not uuid_pattern(audio_id): raise HTTPException(400, "Invalid audio ID")
    asset = db.scalar(select(Resource).where(
        Resource.resource_type == "character_asset", Resource.title == audio_id,
    ))
    if not asset or asset.payload.get("asset_type") != "audio":
        raise HTTPException(404, "Audio asset not found")
    path = service.AUDIO_DIR / f"{audio_id}.wav"
    if not path.is_file(): raise HTTPException(404, "Audio asset not found")
    return FileResponse(path, media_type="audio/wav", filename=f"speech-{audio_id}.wav")

def uuid_pattern(value: str) -> bool:
    import re
    return bool(re.fullmatch(r"[0-9a-fA-F-]{36}", value))

@router.post("/tutor/respond")
def tutor_respond(body: TutorRequest, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    try: character = service.get_character(db, body.character_id)
    except ValueError as exc: raise HTTPException(404, str(exc))
    from app.services import make_chat_reply
    from app.config import settings
    from app.llm import model_is_configured, complete_json, ModelProviderError
    personality = character.payload.get("personality", "friendly_tutor")
    role = character.payload.get("knowledge_role", "general tutor")
    language = character.payload.get("language", "en-IN")
    if model_is_configured():
        try:
            model_result = complete_json(
                f"You are {character.payload.get('name', 'Companion')}, a {personality} character serving as {role}. Respond in language {language}. Be accurate, warm, concise and do not claim actions you did not perform. Return JSON with reply and emotion fields.",
                body.message,
                max_tokens=800,
            )
            reply = model_result.get("reply")
            if not isinstance(reply, str) or not reply.strip() or len(reply) > 12000: raise ValueError("Model returned an invalid reply")
            emotion = model_result.get("emotion", "friendly")
            if emotion not in service.EMOTIONS: emotion = "friendly"
            result = {"reply": reply.strip(), "intent": "character_tutor", "response_mode": "configured-model"}
        except (ModelProviderError, ValueError) as exc:
            raise HTTPException(502, str(exc))
    else:
        result = make_chat_reply(db, body.message)
        emotion = "friendly" if result.get("intent") in {"learning", "planning"} else "thinking"
    speech = service.synthesize_speech(result["reply"], character.payload) if body.speak else None
    if speech and speech.get("audio_id"):
        db.add(Resource(resource_type="character_asset", title=speech["audio_id"],
                        payload={"asset_type": "audio", "character_id": body.character_id,
                                 "created_at": service.utc_now()}))
        db.commit()
    return {"character_id": body.character_id, "reply": result["reply"], "intent": result.get("intent"), "response_mode": result.get("response_mode", "deterministic-local"), "speech": speech,
            "emotion": emotion, "gesture": "presenting"}


@router.post("/avatar/align")
async def avatar_align(file: UploadFile = File(...), transcript: str = Form(...), language: str = Form("en"),
                       db: Session = Depends(get_db), principal=Depends(require_local_access)):
    if file.content_type not in {"audio/wav", "audio/x-wav", "audio/wave", "application/octet-stream"}:
        raise HTTPException(415, "Forced alignment currently accepts PCM WAV audio only")
    raw = await file.read(25 * 1024 * 1024 + 1)
    if len(raw) > 25 * 1024 * 1024:
        raise HTTPException(413, "Audio upload exceeds 25 MB")
    if len(transcript) > 12000 or len(language) > 20:
        raise HTTPException(422, "Transcript or language value exceeds the supported limit")
    try:
        result = service.forced_align_audio(raw, transcript, language)
        db.add(Resource(resource_type="character_asset", title=result["alignment_id"],
                        payload={"asset_type": "alignment", "created_at": service.utc_now()}))
        db.commit()
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))


@router.get("/alignment/{alignment_id}.TextGrid")
def alignment_textgrid(alignment_id: str, db: Session = Depends(get_db), _=Depends(require_local_access)):
    if not uuid_pattern(alignment_id):
        raise HTTPException(400, "Invalid alignment ID")
    asset = db.scalar(select(Resource).where(
        Resource.resource_type == "character_asset", Resource.title == alignment_id,
    ))
    if not asset or asset.payload.get("asset_type") != "alignment":
        raise HTTPException(404, "Alignment asset not found")
    path = service.AUDIO_DIR / f"alignment_{alignment_id}" / "aligned.TextGrid"
    if not path.is_file():
        raise HTTPException(404, "Alignment asset not found")
    return FileResponse(path, media_type="text/plain", filename=f"alignment-{alignment_id}.TextGrid")
