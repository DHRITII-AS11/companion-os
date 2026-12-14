"""Dedicated workspace/task and Creator Studio editorial workflows."""
from __future__ import annotations
from datetime import datetime, timezone
from ipaddress import ip_address
from urllib.parse import urlsplit
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.security import require_local_access
from app.business_intelligence import enforce_usage_limit
from app.daily_os_intelligence import emit_activity_event
from app.integrations import publish_linkedin_text_post, publish_youtube_video, publish_instagram_image

router = APIRouter(prefix="/api/v1/productivity", tags=["Workspaces & Creator Studio"])

def now() -> str: return datetime.now(timezone.utc).isoformat()
def _row(db: Session, kind: str, item_id: int) -> Resource:
    row = db.get(Resource, item_id)
    if not row or row.resource_type != kind: raise HTTPException(404, f"{kind.replace('_',' ').title()} not found")
    return row
def _view(row: Resource):
    return {"id": row.id, "title": row.title, "status": row.status, **row.payload, "created_at": row.created_at.isoformat() if row.created_at else None, "updated_at": row.updated_at.isoformat() if row.updated_at else None}

class WorkspaceCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=3000)
    template: Literal["general", "engineering", "learning", "creator", "career"] = "general"

class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=4000)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    due_date: str | None = Field(default=None, max_length=40)

class TaskPatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    description: str | None = Field(default=None, max_length=4000)
    status: Literal["todo", "in_progress", "blocked", "done"] | None = None
    priority: Literal["low", "medium", "high", "urgent"] | None = None
    due_date: str | None = Field(default=None, max_length=40)

class DraftCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    platform: Literal["LinkedIn", "YouTube", "Instagram", "X", "Blog", "GitHub", "General"] = "General"
    body: str = Field(default="", max_length=20000)
    audience: str = Field(default="", max_length=500)

class DraftPatch(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    body: str | None = Field(default=None, max_length=20000)
    platform: Literal["LinkedIn", "YouTube", "Instagram", "X", "Blog", "GitHub", "General"] | None = None
    audience: str | None = Field(default=None, max_length=500)

class Transition(BaseModel):
    state: Literal["draft", "review", "ready", "published", "archived"]
    notes: str = Field(default="", max_length=4000)

class SocialPublishRequest(BaseModel):
    confirm_publish: bool = False

class PublicationReconcile(BaseModel):
    state: Literal["published", "not_published"]
    confirm_reconcile: bool = False
    notes: str = Field(min_length=10, max_length=2000)

class ManualPublishRequest(BaseModel):
    confirm_publish: bool = False
    external_url: str | None = Field(default=None,max_length=2048)
    notes: str = Field(default="",max_length=2000)

class InstagramPublishRequest(BaseModel):
    confirm_publish: bool = False
    image_url: str = Field(min_length=8,max_length=2048)


def _claim_external_publication(db: Session, row: Resource, owner_id: str) -> Resource:
    """Atomically reserve a reviewed draft before making an irreversible provider call."""
    if row.status != "ready":
        raise HTTPException(409, "Only reviewed Ready drafts can be published.")
    payload = {**row.payload, "publication_state": "publishing",
               "publication_attempted_at": now(), "publication_error": None}
    claimed = db.execute(
        update(Resource).where(
            Resource.id == row.id,
            Resource.owner_id == owner_id,
            Resource.resource_type == "content_draft",
            Resource.status == "ready",
            Resource.updated_at == row.updated_at,
        ).values(status="publishing", payload=payload, updated_at=datetime.now(timezone.utc))
        .execution_options(synchronize_session=False)
    )
    if claimed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "This draft was changed or claimed by another publication request.")
    db.commit()
    db.expire(row)
    db.refresh(row)
    return row


def _mark_publication_outcome_unknown(db: Session, row: Resource, exc: Exception) -> None:
    # A transport/provider error can occur after the remote side effect succeeded.
    # Keep the draft locked until the owner reconciles provider state; never retry blindly.
    row.payload = {**row.payload, "publication_state": "outcome_unknown",
                   "publication_error": type(exc).__name__, "publication_error_at": now()}
    db.commit()


@router.post("/creator/drafts/{draft_id}/reconcile-publication")
def reconcile_external_publication(
    draft_id: int, body: PublicationReconcile,
    db: Session = Depends(get_db), principal=Depends(require_local_access),
):
    row = _row(db, "content_draft", draft_id)
    if not body.confirm_reconcile:
        raise HTTPException(409, "Explicit confirmation is required to reconcile provider publication state.")
    if row.status != "publishing" or row.payload.get("publication_state") not in {"publishing", "outcome_unknown"}:
        raise HTTPException(409, "This draft has no unresolved external publication attempt.")
    if body.state == "published":
        row.status = "published"
        row.payload = {**row.payload, "editorial_state": "published",
                       "publication_state": "manually_reconciled_published",
                       "publication_reconciled_at": now(), "publication_notes": body.notes}
    else:
        row.status = "review"
        row.payload = {**row.payload, "editorial_state": "review",
                       "publication_state": "not_published_reconciled",
                       "publication_reconciled_at": now(), "publication_notes": body.notes,
                       "review_invalidated_at": now(),
                       "review_invalidation_reason": "Provider state was reconciled as not published; re-review is required."}
    db.commit()
    db.refresh(row)
    return _view(row)


def _validate_public_https_media_url(value: str) -> str:
    """Require a public HTTPS image URL before asking Meta to fetch remote media."""
    try:
        parsed = urlsplit(value.strip())
        host = (parsed.hostname or "").rstrip(".").casefold()
    except ValueError as exc:
        raise HTTPException(422, "Instagram media URL is malformed.") from exc
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise HTTPException(422, "Instagram media must use a public HTTPS URL without embedded credentials.")
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise HTTPException(422, "Instagram media URL must use a publicly reachable host.")
    try:
        address = ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise HTTPException(422, "Instagram media URL must not target a private or reserved IP address.")
    return value.strip()

@router.get("/workspaces")
def workspaces(db: Session = Depends(get_db), _=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "workspace").order_by(Resource.updated_at.desc())).all()
    return [_view(row) for row in rows]

@router.post("/workspaces")
def workspace_create(body: WorkspaceCreate, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    enforce_usage_limit(db, "workspaces_total")
    row = Resource(resource_type="workspace", title=body.title, status="active", payload={"description": body.description, "template": body.template, "created_at": now()})
    db.add(row); db.commit(); db.refresh(row)
    return _view(row)

@router.get("/workspaces/{workspace_id}/tasks")
def workspace_tasks(workspace_id: int, db: Session = Depends(get_db), _=Depends(require_local_access)):
    _row(db, "workspace", workspace_id)
    rows = db.scalars(select(Resource).where(Resource.resource_type == "task").order_by(Resource.updated_at.desc())).all()
    return [_view(row) for row in rows if row.payload.get("workspace_id") == workspace_id]

@router.post("/workspaces/{workspace_id}/tasks")
def task_create(workspace_id: int, body: TaskCreate, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    _row(db, "workspace", workspace_id)
    enforce_usage_limit(db, "tasks_per_month")
    row = Resource(resource_type="task", title=body.title, status="todo", payload={**body.model_dump(), "workspace_id": workspace_id, "created_at": now(), "updated_at": now()})
    db.add(row); db.commit(); db.refresh(row)
    return _view(row)

@router.patch("/workspaces/{workspace_id}/tasks/{task_id}")
def task_update(workspace_id: int, task_id: int, body: TaskPatch, db: Session = Depends(get_db), _=Depends(require_local_access)):
    _row(db, "workspace", workspace_id)
    row = _row(db, "task", task_id)
    if row.payload.get("workspace_id") != workspace_id: raise HTTPException(404, "Task does not belong to this workspace")
    data = body.model_dump(exclude_unset=True)
    row.title = data.pop("title", row.title)
    row.payload = {**row.payload, **data, "updated_at": now()}
    row.status = data.get("status", row.status)
    db.commit(); db.refresh(row)
    return _view(row)

@router.get("/creator/drafts")
def drafts(db: Session = Depends(get_db), _=Depends(require_local_access)):
    rows = db.scalars(select(Resource).where(Resource.resource_type == "content_draft").order_by(Resource.updated_at.desc())).all()
    return [_view(row) for row in rows]

@router.post("/creator/drafts")
def draft_create(body: DraftCreate, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    enforce_usage_limit(db, "creator_drafts_per_month")
    payload = {**body.model_dump(), "editorial_state": "draft", "publication_state": "not_published", "revision": 1, "revisions": [], "created_at": now(), "updated_at": now()}
    row = Resource(owner_id=principal["user_id"], resource_type="content_draft", title=body.title, status="draft", payload=payload)
    db.add(row); db.flush()
    emit_activity_event(db, owner_id=principal["user_id"], source="creative_zone", activity_type="creative_work",
                        action="creator_draft_created", outcome="started",
                        evidence_ref=f"creator-draft:{row.id}:revision:1",
                        idempotency_key=f"creator-draft:{row.id}:revision:1")
    db.commit(); db.refresh(row)
    return _view(row)

@router.patch("/creator/drafts/{draft_id}")
def draft_update(draft_id: int, body: DraftPatch, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _row(db, "content_draft", draft_id)
    if row.status in {"published", "archived"}: raise HTTPException(409, "Published or archived drafts are immutable")
    data = body.model_dump(exclude_unset=True)
    history = list(row.payload.get("revisions", []))
    history.append({"revision": row.payload.get("revision", 1), "saved_at": row.payload.get("updated_at", now()), "title": row.title, "body": row.payload.get("body", "")})
    row.title = data.pop("title", row.title)
    was_ready=row.status=="ready"
    row.payload = {**row.payload, **data, "revision": int(row.payload.get("revision", 1)) + 1, "revisions": history[-50:], "updated_at": now()}
    if was_ready:
        row.status="review"
        row.payload={**row.payload,"editorial_state":"review","review_invalidated_at":now(),"review_invalidation_reason":"Content changed after review; a new review is required."}
    emit_activity_event(db, owner_id=principal["user_id"], source="creative_zone", activity_type="creative_work",
                        action="creator_draft_revision_saved", outcome="submitted",
                        evidence_ref=f"creator-draft:{row.id}:revision:{row.payload.get('revision', 1)}",
                        idempotency_key=f"creator-draft:{row.id}:revision:{row.payload.get('revision', 1)}")
    db.commit(); db.refresh(row)
    return _view(row)

@router.post("/creator/drafts/{draft_id}/transition")
def draft_transition(draft_id: int, body: Transition, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    row = _row(db, "content_draft", draft_id)
    current, target = row.status, body.state
    allowed = {"draft": {"review", "archived"}, "review": {"draft", "ready", "archived"}, "ready": {"review", "archived"}, "published": {"archived"}, "archived": set()}
    if target not in allowed.get(current, set()): raise HTTPException(409, f"Invalid editorial transition: {current} → {target}")
    if target == "review" and len(str(row.payload.get("body", "")).strip()) < 20: raise HTTPException(409, "Add at least 20 characters before review")
    if target == "ready" and not body.notes.strip(): raise HTTPException(409, "Review notes are required before marking a draft ready")
    row.status = target
    row.payload = {**row.payload, "editorial_state": target, "publication_state": "published" if target == "published" else row.payload.get("publication_state", "not_published"), "transition_notes": body.notes, "updated_at": now()}
    outcome = {"draft": "started", "review": "submitted", "ready": "reviewed", "published": "completed", "archived": "abandoned"}[target]
    emit_activity_event(db, owner_id=principal["user_id"], source="creative_zone", activity_type="creative_work",
                        action=f"creator_draft_{target}", outcome=outcome,
                        evidence_ref=f"creator-draft:{row.id}:revision:{row.payload.get('revision', 1)}",
                        idempotency_key=f"creator-draft:{row.id}:transition:{target}:revision:{row.payload.get('revision', 1)}")
    db.commit(); db.refresh(row)
    return _view(row)


@router.post("/creator/drafts/{draft_id}/publish-linkedin")
def creator_publish_linkedin(draft_id: int, body: SocialPublishRequest, db: Session=Depends(get_db), principal=Depends(require_local_access)):
    row=_row(db,"content_draft",draft_id)
    if not body.confirm_publish: raise HTTPException(409,"Explicit confirmation is required before publishing externally")
    if row.payload.get("platform")!="LinkedIn": raise HTTPException(422,"This publisher currently supports LinkedIn text posts only")
    row = _claim_external_publication(db, row, principal["user_id"])
    try:
        result=publish_linkedin_text_post(db,str(row.payload.get("body", "")))
    except Exception as exc:
        _mark_publication_outcome_unknown(db, row, exc)
        raise
    row.status="published";row.payload={**row.payload,"editorial_state":"published","publication_state":"published","published_at":now(),"publication_result":result,"updated_at":now()}
    db.commit();db.refresh(row)
    return {"draft":_view(row),"publication":result}


@router.post("/creator/drafts/{draft_id}/mark-published")
def creator_mark_manually_published(draft_id: int, body: ManualPublishRequest, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=_row(db,"content_draft",draft_id)
    if not body.confirm_publish: raise HTTPException(409,"Explicit confirmation is required to record a manual external publication")
    if row.status!="ready": raise HTTPException(409,"Only reviewed Ready drafts can be marked published")
    external_url=body.external_url
    if external_url:
        parsed=urlsplit(external_url)
        if parsed.scheme not in {"https","http"} or not parsed.hostname or parsed.username or parsed.password:
            raise HTTPException(422,"External publication URL must be a valid HTTP(S) URL without embedded credentials")
    row.status="published";row.payload={**row.payload,"editorial_state":"published","publication_state":"manually_confirmed","published_at":now(),"external_url":external_url,"publication_notes":body.notes,"updated_at":now()}
    db.commit();db.refresh(row)
    return _view(row)


@router.post("/creator/drafts/{draft_id}/publish-youtube")
def creator_publish_youtube(draft_id: int, file: UploadFile=File(...), title: str=Form(...), description: str=Form(default=""), privacy_status: str=Form(default="private"), confirm_publish: bool=Form(default=False), db: Session=Depends(get_db), principal=Depends(require_local_access)):
    row=_row(db,"content_draft",draft_id)
    if not confirm_publish: raise HTTPException(409,"Explicit confirmation is required before uploading a video")
    if row.payload.get("platform")!="YouTube": raise HTTPException(422,"Only YouTube drafts can use the video uploader")
    if file.content_type not in {"video/mp4","video/quicktime","video/webm"}: raise HTTPException(415,"Supported video types: MP4, MOV and WebM")
    if not title.strip() or len(title) > 100 or len(description) > 5000:
        raise HTTPException(422, "YouTube title must contain 1–100 characters and description at most 5,000 characters.")
    if privacy_status not in {"private", "unlisted", "public"}:
        raise HTTPException(422, "YouTube privacy must be private, unlisted or public.")
    file.file.seek(0,2);size=file.file.tell();file.file.seek(0)
    if size>250*1024*1024: raise HTTPException(413,"Video exceeds the 250 MB upload limit")
    header=file.file.read(16);file.file.seek(0)
    valid_signature=(file.content_type in {"video/mp4","video/quicktime"} and len(header)>=12 and header[4:8]==b"ftyp") or (file.content_type=="video/webm" and header.startswith(b"\x1aE\xdf\xa3"))
    if not valid_signature: raise HTTPException(415,"Video bytes do not match the declared MP4, MOV or WebM type")
    row = _claim_external_publication(db, row, principal["user_id"])
    try:
        result=publish_youtube_video(db,title,description,file.file,file.content_type,size,privacy_status)
    except Exception as exc:
        _mark_publication_outcome_unknown(db, row, exc)
        raise
    row.status="published";row.payload={**row.payload,"editorial_state":"published","publication_state":"published","published_at":now(),"publication_result":result,"updated_at":now()}
    db.commit();db.refresh(row)
    return {"draft":_view(row),"publication":result}


@router.post("/creator/drafts/{draft_id}/publish-instagram")
def creator_publish_instagram(draft_id: int, body: InstagramPublishRequest, db: Session=Depends(get_db), principal=Depends(require_local_access)):
    row=_row(db,"content_draft",draft_id)
    if not body.confirm_publish: raise HTTPException(409,"Explicit confirmation is required before publishing to Instagram")
    if row.payload.get("platform")!="Instagram": raise HTTPException(422,"Only Instagram drafts can use the image publisher")
    image_url = _validate_public_https_media_url(body.image_url)
    row = _claim_external_publication(db, row, principal["user_id"])
    try:
        result=publish_instagram_image(db,str(row.payload.get("body", "")),image_url)
    except Exception as exc:
        _mark_publication_outcome_unknown(db, row, exc)
        raise
    row.status="published";row.payload={**row.payload,"editorial_state":"published","publication_state":"published","published_at":now(),"publication_result":result,"updated_at":now()}
    db.commit();db.refresh(row)
    return {"draft":_view(row),"publication":result}
