"""Owner-scoped Academy assignment evidence intake and instructor review."""
from __future__ import annotations
import base64, hashlib, mimetypes, os
from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings
from app.db import get_db, SessionLocal
from app.models import Resource
from app.security import require_local_access
from app.academy_content import course_row, lesson_row
from app.academy_practice import build_practice_sheet
from app.llm import model_is_configured, complete_json
router=APIRouter(prefix="/api/v1/academy/evidence",tags=["Academy Assignment Evidence"])
MAX_BYTES=12*1024*1024
TYPES={".txt":"text/plain",".md":"text/markdown",".csv":"text/csv",".html":"text/html",".ipynb":"application/x-ipynb+json",".rtf":"application/rtf",".pptx":"application/vnd.openxmlformats-officedocument.presentationml.presentation",".xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",".pdf":"application/pdf",".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".py":"text/x-python",".js":"text/javascript",".ts":"text/typescript",".java":"text/x-java-source",".c":"text/x-c",".cpp":"text/x-c++",".png":"image/png",".jpg":"image/jpeg",".jpeg":"image/jpeg",".webp":"image/webp",".gif":"image/gif",".mp3":"audio/mpeg",".wav":"audio/wav",".m4a":"audio/mp4",".ogg":"audio/ogg",".aac":"audio/aac",".flac":"audio/flac",".mp4":"video/mp4",".webm":"video/webm",".mov":"video/quicktime",".mkv":"video/x-matroska"}
def stamp(): return datetime.now(timezone.utc).isoformat()
def reviewer(principal):
    allowed={x.strip() for x in settings.academy_reviewer_ids.split(",") if x.strip()}
    if principal["user_id"] not in allowed: raise HTTPException(403,"Instructor review access is not configured.")
def valid_signature(ext, raw):
    if ext == ".pdf": return raw.startswith(b"%PDF-")
    if ext == ".png": return raw.startswith(bytes([137,80,78,71,13,10,26,10]))
    if ext in {".jpg", ".jpeg"}: return raw.startswith(bytes([255,216,255]))
    if ext == ".webp": return raw.startswith(b"RIFF") and raw[8:12] == b"WEBP"
    if ext == ".gif": return raw.startswith((b"GIF87a", b"GIF89a"))
    if ext in {".docx", ".pptx", ".xlsx"}: return raw.startswith(b"PK")
    if ext == ".wav": return raw.startswith(b"RIFF") and raw[8:12] == b"WAVE"
    if ext == ".mp3": return raw.startswith(b"ID3") or raw[:2] in (bytes([255,251]),bytes([255,243]),bytes([255,242]))
    if ext in {".m4a", ".mp4"}: return len(raw)>12 and raw[4:8] == b"ftyp"
    if ext == ".webm" or ext == ".mkv": return raw.startswith(bytes([26,69,223,163]))
    if ext == ".ogg": return raw.startswith(b"OggS")
    if ext == ".flac": return raw.startswith(b"fLaC")
    if ext == ".aac": return raw[:2] in (bytes([255,241]), bytes([255,249]))
    return True


def normalize_analysis_result(result: Any) -> dict[str, Any]:
    """Reject malformed model judgements and bound every returned rubric field."""
    if not isinstance(result, dict):
        return {"status": "analysis_unavailable", "message": "The evaluator returned an invalid result; instructor review is required."}
    judgement = result.get("judgement")
    if judgement not in {"meets", "partially_meets", "does_not_meet", "insufficient_evidence"}:
        return {"status": "analysis_unavailable", "message": "The evaluator did not return a valid rubric judgement; instructor review is required."}
    raw_scores = result.get("dimension_scores", {})
    if not isinstance(raw_scores, dict):
        return {"status": "analysis_unavailable", "message": "The evaluator returned invalid rubric dimensions; instructor review is required."}
    scores = {}
    for key, value in list(raw_scores.items())[:20]:
        if type(value) is not int or value < 0 or value > 4:
            return {"status": "analysis_unavailable", "message": "The evaluator returned out-of-range rubric scores; instructor review is required."}
        scores[str(key)[:80]] = value
    confidence = result.get("confidence")
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1:
        return {"status": "analysis_unavailable", "message": "The evaluator did not return valid confidence; instructor review is required."}
    def strings(name):
        value = result.get(name, [])
        if not isinstance(value, list):
            return []
        return [str(item).strip()[:1200] for item in value[:20] if str(item).strip()]
    return {"status": "analysed", "result": {
        "judgement": judgement, "dimension_scores": scores,
        "evidence_quotes": strings("evidence_quotes"), "strengths": strings("strengths"),
        "gaps": strings("gaps"), "confidence": float(confidence),
        "next_steps": strings("next_steps"),
    }}


def _extract_office_or_notebook(ext: str, raw: bytes) -> str:
    """Extract bounded readable content from presentations, spreadsheets and notebooks."""
    import json, zipfile, io, re
    if ext in {".pptx", ".xlsx"}:
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                infos=archive.infolist()
                if len(infos)>300 or sum(info.file_size for info in infos)>30*1024*1024 or any(info.file_size>5*1024*1024 for info in infos):
                    raise HTTPException(413, "Office document expands beyond the safe extraction limits.")
                if ext == ".pptx":
                    names = sorted(name for name in archive.namelist()
                                   if name.startswith("ppt/slides/slide") and name.endswith(".xml"))
                    values = []
                    for name in names[:100]:
                        root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(archive.read(name))
                        values.extend(node.text or "" for node in root.iter() if node.tag.endswith("}t"))
                    return "\\n".join(values)[:30000]
                shared = []
                if "xl/sharedStrings.xml" in archive.namelist():
                    root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(archive.read("xl/sharedStrings.xml"))
                    shared = ["".join(node.text or "" for node in item.iter() if node.tag.endswith("}t")) for item in root]
                sheets = sorted(name for name in archive.namelist()
                                if name.startswith("xl/worksheets/sheet") and name.endswith(".xml"))
                values = []
                for name in sheets[:30]:
                    root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(archive.read(name))
                    for cell in root.iter():
                        if not cell.tag.endswith("}c"):
                            continue
                        value = next((child.text for child in cell if child.tag.endswith("}v")), None)
                        if value is None:
                            value = "".join(child.text or "" for child in cell.iter() if child.tag.endswith("}t"))
                        elif cell.attrib.get("t") == "s":
                            try: value = shared[int(value)]
                            except (ValueError, IndexError): pass
                        if value: values.append(str(value))
                return " | ".join(values)[:30000]
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(422, f"Office document could not be safely extracted ({type(exc).__name__}).")
    if ext == ".ipynb":
        try:
            notebook = json.loads(raw.decode("utf-8-sig"))
            cells = notebook.get("cells", [])
            return "\\n".join("".join(cell.get("source", [])) for cell in cells[:300]
                               if isinstance(cell, dict) and cell.get("cell_type") in {"markdown", "code"})[:30000]
        except Exception:
            raise HTTPException(422, "Notebook is not valid UTF-8 Jupyter JSON.")
    if ext == ".html":
        from html.parser import HTMLParser
        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__(); self.parts=[]; self.hidden=0
            def handle_starttag(self, tag, attrs):
                if tag in {"script","style","noscript"}: self.hidden+=1
            def handle_endtag(self, tag):
                if tag in {"script","style","noscript"} and self.hidden: self.hidden-=1
            def handle_data(self, data):
                if not self.hidden: self.parts.append(data)
        parser=TextExtractor()
        try: parser.feed(raw.decode("utf-8-sig"))
        except UnicodeDecodeError: raise HTTPException(422, "HTML evidence must be UTF-8.")
        return " ".join(parser.parts)[:30000]
    if ext == ".rtf":
        try: text=raw.decode("utf-8-sig",errors="replace")
        except Exception: text=raw.decode("latin-1",errors="replace")
        text=re.sub(r"\\'[0-9a-fA-F]{2}", " ", text)
        return re.sub(r"\\[a-zA-Z]+-?\\d* ?", " ", text).replace("{"," ").replace("}"," ")[:30000]
    return ""


def _text_analysis(text: str, prompt: str) -> dict[str, Any]:
    """Evaluate extracted transcript/document text with explicit provenance."""
    if not model_is_configured():
        return {"status": "awaiting_model", "message": "Text extracted; configure a compatible model for rubric-based analysis."}
    try:
        result = complete_json(
            "You are a supportive but exacting engineering instructor. Evaluate only supplied evidence against the rubric. Return JSON: judgement (meets/partially_meets/does_not_meet/insufficient_evidence), dimension_scores (0-4), evidence_quotes, strengths, gaps, confidence (0-1), next_steps. Never claim tests ran without proof.",
            prompt + "\n\nSUBMITTED EVIDENCE:\n" + text[:24000], max_tokens=1400)
    except Exception as exc:
        return {"status": "analysis_unavailable", "message": f"Model evaluation unavailable ({type(exc).__name__}); instructor review is required."}
    return normalize_analysis_result(result)


def _transcribe_audio(raw: bytes, filename: str, mime: str) -> tuple[str | None, str | None]:
    if not model_is_configured():
        return None, "speech provider is not configured"
    import httpx
    endpoint = settings.ai_base_url.rstrip("/") + "/audio/transcriptions"
    try:
        response = httpx.post(endpoint, headers={"Authorization": f"Bearer {settings.ai_api_key}"},
            data={"model": settings.ai_transcription_model},
            files={"file": (filename, raw, mime)}, timeout=90, follow_redirects=False)
        response.raise_for_status()
        transcript = response.json().get("text", "")
        return (transcript[:30000], None) if isinstance(transcript, str) and transcript.strip() else (None, "no usable speech transcript")
    except Exception as exc:
        return None, f"transcription unavailable ({type(exc).__name__})"


def analyze(ext,mime,raw,filename,prompt):
    if ext in {".txt",".md",".csv",".py",".js",".ts",".java",".c",".cpp"}:
        try: text=raw.decode("utf-8-sig")
        except UnicodeDecodeError: raise HTTPException(422,"Text/code evidence must be UTF-8.")
    elif ext in {".pdf",".docx"}:
        from app.knowledge_library import _extract
        text,_=_extract(filename,raw)
    elif ext in {".pptx",".xlsx",".ipynb",".html",".rtf"}:
        text=_extract_office_or_notebook(ext,raw)
    elif ext in {".png",".jpg",".jpeg",".webp",".gif"}:
        if not model_is_configured(): return {"status":"awaiting_model","message":"Image stored; configure a vision-capable provider for analysis."}
        from app.llm import complete_vision_json
        try:
            result=complete_vision_json("Evaluate only visible evidence against the assignment rubric. Return judgement, dimension_scores (0-4), evidence_quotes, strengths, gaps, confidence (0-1), next_steps. Do not infer unseen work.",prompt,mime,raw)
        except Exception as exc:
            return {"status": "analysis_unavailable", "message": f"Vision evaluation unavailable ({type(exc).__name__}); instructor review is required."}
        return normalize_analysis_result(result)
    elif ext in {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac"}:
        transcript, error = _transcribe_audio(raw, filename, mime)
        if not transcript:
            return {"status": "awaiting_model" if not model_is_configured() else "analysis_unavailable",
                    "message": f"Audio stored; {error or 'transcription unavailable'}. Instructor review is required."}
        evaluated = _text_analysis(transcript, prompt + " Assess spoken content only; vocal delivery and non-speech audio are not scored.")
        evaluated["transcript"] = transcript
        evaluated["limitations"] = "Transcript-based content assessment only; vocal delivery and non-speech audio were not assessed."
        return evaluated
    elif ext in {".mp4", ".webm", ".mov", ".mkv"}:
        import subprocess, tempfile
        ffmpeg_binary = os.getenv("FFMPEG_BINARY")
        if not ffmpeg_binary:
            try:
                from imageio_ffmpeg import get_ffmpeg_exe
                ffmpeg_binary = get_ffmpeg_exe()
            except ImportError:
                ffmpeg_binary = "ffmpeg"
        with tempfile.TemporaryDirectory(prefix="academy-video-") as directory:
            source = os.path.join(directory, "submission" + ext)
            with open(source, "wb") as handle: handle.write(raw)
            frames = []
            for index, seconds in enumerate((0, 5, 10, 20, 30, 45)):
                target = os.path.join(directory, f"frame-{index}.jpg")
                try:
                    subprocess.run([ffmpeg_binary, "-v", "error", "-ss", str(seconds), "-i", source, "-frames:v", "1", "-vf", "scale=1280:-2", target], capture_output=True, timeout=12, check=True)
                    with open(target, "rb") as handle: frames.append(handle.read())
                except (FileNotFoundError, subprocess.SubprocessError):
                    continue
            if not frames: return {"status": "awaiting_video_analyzer", "message": "Video stored; ffmpeg is required for sampled-frame analysis."}
            if not model_is_configured(): return {"status": "awaiting_model", "sampled_frames": len(frames), "message": "Video frames sampled; configure a vision-capable provider."}
            # Extract a bounded audio segment where a track exists. Missing audio is valid.
            transcript = None
            audio_path = os.path.join(directory, "audio.wav")
            try:
                subprocess.run([ffmpeg_binary, "-v", "error", "-i", source, "-vn", "-t", "180", "-ac", "1", "-ar", "16000", "-f", "wav", audio_path], capture_output=True, timeout=35, check=True)
                with open(audio_path, "rb") as handle:
                    audio_bytes = handle.read(6 * 1024 * 1024 + 1)
                if audio_bytes and len(audio_bytes) <= 6 * 1024 * 1024:
                    transcript, _audio_error = _transcribe_audio(audio_bytes, "video-audio.wav", "audio/wav")
            except (FileNotFoundError, subprocess.SubprocessError, OSError):
                transcript = None
            from app.llm import complete_vision_json
            audio_context = ("\nSpoken audio transcript (content only):\n" + transcript[:12000]) if transcript else "\nNo usable audio transcript was available."
            try:
                result = complete_vision_json("Evaluate only visible sampled frames and supplied transcript against the assignment rubric. Return judgement, dimension_scores (0-4), evidence_quotes, strengths, gaps, confidence (0-1), next_steps. Do not infer events between sampled frames or sounds not represented in the transcript.", prompt + f" Video represented by {len(frames)} sampled frames." + audio_context, "image/jpeg", frames[0], extra_images=frames[1:])
            except Exception as exc:
                return {"status": "analysis_unavailable", "sampled_frames": len(frames), "message": f"Video evaluation unavailable ({type(exc).__name__}); instructor review is required."}
            evaluated=normalize_analysis_result(result)
            evaluated["sampled_frames"] = len(frames)
            evaluated["audio_transcript_available"] = bool(transcript)
            if transcript: evaluated["audio_transcript"] = transcript
            evaluated["limitations"] = "Sparse frame sampling and transcript-based audio analysis only; vocal delivery and unsampled moments were not assessed."
            return evaluated
    else: raise HTTPException(415,"Unsupported evidence format.")
    if not model_is_configured(): return {"status":"awaiting_model","extracted_text":text[:30000],"message":"Text extracted; configure an AI provider for rubric-based evaluation."}
    evaluated=_text_analysis(text,prompt)
    evaluated["extracted_text"]=text[:30000]
    return evaluated
@router.post("/submit")
async def submit(course_id:int=Form(...),lesson_id:int=Form(...),homework_id:str=Form(...),file:UploadFile=File(...),db:Session=Depends(get_db),principal=Depends(require_local_access)):
    course=course_row(db,course_id); lesson=lesson_row(db,course_id,lesson_id)
    task=next((x for x in build_practice_sheet(lesson.payload,course.title)["homework"] if x["id"]==homework_id),None)
    if not task: raise HTTPException(404,"Homework task not found.")
    raw=await file.read(MAX_BYTES+1)
    if not raw: raise HTTPException(422,"Empty evidence file.")
    if len(raw)>MAX_BYTES: raise HTTPException(413,"Evidence limit is 12 MB.")
    filename=(file.filename or "evidence").replace("\\","/").split("/")[-1][:180]
    ext=os.path.splitext(filename)[1].lower(); mime=(file.content_type or mimetypes.guess_type(filename)[0] or "").lower()
    aliases={".md":{"text/plain"},".csv":{"application/vnd.ms-excel","text/plain"},".html":{"text/plain"},".ipynb":{"application/json","text/plain"},".rtf":{"text/rtf","text/plain"},".py":{"text/plain","application/octet-stream"},".js":{"application/javascript","text/plain","application/octet-stream"},".ts":{"application/typescript","text/plain","application/octet-stream"},".java":{"text/plain","application/octet-stream"},".c":{"text/plain","application/octet-stream"},".cpp":{"text/plain","application/octet-stream"}}
    if ext not in TYPES or (mime!=TYPES[ext] and mime not in aliases.get(ext,set())): raise HTTPException(415,"Unsupported file type or MIME mismatch.")
    if not valid_signature(ext,raw): raise HTTPException(415,"File signature does not match the selected file type.")
    rubric=task.get("acceptance_criteria",[])
    prompt=f"Course: {course.title}. Lesson: {lesson.title}. Task: {task['title']}. Brief: {task['brief']}. Deliverable: {task['deliverable']}. Rubric: "+ " | ".join(rubric)
    analysis=analyze(ext,mime,raw,filename,prompt)
    row=Resource(resource_type="academy_homework_evidence",owner_id=principal["user_id"],title=task["title"]+" — "+filename,status=analysis["status"],payload={"course_id":course_id,"lesson_id":lesson_id,"homework_id":homework_id,"filename":filename,"mime_type":mime,"size_bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"blob_base64":base64.b64encode(raw).decode(),"rubric":rubric,"analysis":analysis,"review_status":"pending","review":None,"submitted_at":stamp()})
    db.add(row);db.commit();db.refresh(row)
    return {"id":row.id,"status":row.status,"review_status":"pending","filename":filename,"analysis":{k:v for k,v in analysis.items() if k!="extracted_text"},"message":"Evidence stored. Automated analysis is preliminary; instructor review remains pending."}
@router.get("/mine")
def mine(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type.in_(("academy_homework_evidence","academy_assessment_submission")),Resource.owner_id==principal["user_id"]).order_by(Resource.created_at.desc()).limit(100)).all()
    return [{"id":r.id,"title":r.title,"status":r.status,"submission_type":r.resource_type,
             "review_status":r.payload.get("review_status"),
             "analysis":{k:v for k,v in r.payload.get("analysis",{}).items() if k!="extracted_text"},
             "review":r.payload.get("review"),"written_answers":r.payload.get("written_answers",{}),
             "homework_submissions":r.payload.get("homework_submissions",{}),
             "mcq_score":r.payload.get("mcq"),"submitted_at":r.payload.get("submitted_at")} for r in rows]
@router.get("/review-queue")
def queue(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    reviewer(principal)
    with SessionLocal() as review_db:
        rows=review_db.scalars(select(Resource).where(Resource.resource_type.in_(("academy_homework_evidence","academy_assessment_submission")),Resource.status!="reviewed").order_by(Resource.created_at.asc()).limit(200)).all()
        pending=[r for r in rows if r.payload.get("review_status")=="pending" or r.resource_type=="academy_homework_evidence"]
        return [{"id":r.id,"owner_id":r.owner_id,"title":r.title,"submission_type":r.resource_type,
                 "filename":r.payload.get("filename"),"mime_type":r.payload.get("mime_type"),
                 "written_answers":r.payload.get("written_answers",{}),"homework_submissions":r.payload.get("homework_submissions",{}),
                 "analysis":{k:v for k,v in r.payload.get("analysis",{}).items() if k!="extracted_text"},
                 "submitted_at":r.payload.get("submitted_at")} for r in pending]
@router.get("/{evidence_id}/file")
def evidence_file(evidence_id:int,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    reviewer(principal)
    with SessionLocal() as review_db:
        row=review_db.scalar(select(Resource).where(Resource.id==evidence_id,Resource.resource_type.in_(("academy_homework_evidence","academy_assessment_submission"))))
        if row is None: raise HTTPException(404,"Evidence not found.")
        try: raw=base64.b64decode(row.payload["blob_base64"],validate=True)
        except Exception: raise HTTPException(410,"Stored evidence bytes are unavailable.")
        safe_ext=os.path.splitext(row.payload.get("filename",""))[1].lower()
        return Response(content=raw,media_type=row.payload.get("mime_type","application/octet-stream"),
            headers={"Content-Disposition":f'attachment; filename="academy-evidence-{row.id}{safe_ext}"',
                     "Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})
class ReviewInput(BaseModel):
    judgement:str=Field(pattern=r"^(meets|partially_meets|does_not_meet|insufficient_evidence)$")
    dimension_scores:dict[str,int]=Field(default_factory=dict)
    feedback:str=Field(min_length=20,max_length=6000)
    next_steps:list[str]=Field(default_factory=list,max_length=20)
@router.post("/{evidence_id}/review")
def review(evidence_id:int,body:ReviewInput,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    reviewer(principal)
    if any(type(v)is not int or v<0 or v>4 for v in body.dimension_scores.values()): raise HTTPException(422,"Rubric scores must be integers from 0 to 4.")
    with SessionLocal() as review_db:
        row=review_db.scalar(select(Resource).where(
            Resource.id==evidence_id,
            Resource.resource_type.in_(("academy_homework_evidence","academy_assessment_submission"))))
        if row is None: raise HTTPException(404,"Submission not found.")
        payload=row.payload or {}
        if payload.get("review_status") not in {"pending","reviewed"}:
            raise HTTPException(409,"This submission is not awaiting instructor review.")
        review={"reviewer_id":principal["user_id"],"judgement":body.judgement,
                "dimension_scores":body.dimension_scores,"feedback":body.feedback.strip(),
                "next_steps":body.next_steps,"reviewed_at":stamp()}
        row.payload={**payload,"review_status":"reviewed","review":review}
        row.status="reviewed";review_db.commit()
        return {"id":row.id,"status":"reviewed","submission_type":row.resource_type,"review":review}
