"""FastAPI composition root for Companion OS."""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import asyncio
import json
from urllib.parse import urlencode
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware
from app.middleware import RequestSizeLimitMiddleware
from fastapi import Request
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.config import settings
from app.db import engine, get_db, SessionLocal, SHARED_RESOURCE_TYPES
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from pathlib import Path
from app.models import Resource, Conversation, Message, Memory, Workflow, WorkflowStep, PaymentWebhookEvent, Notification, RateLimitBucket, SecurityAuditEvent, BusinessLedgerEntry
from app.schemas import ResourceCreate, ResourceUpdate, ChatRequest, MemoryCreate, MemoryUpdate, MissionRequest, AcademyStageEvidence, AcademyAssessmentRequest, AcademyProjectSubmission, AcademyProjectReview, SandboxRunRequest, TutorFeedbackRequest, GitHubPublishRequest, RazorpayOrderRequest, RazorpayVerifyRequest, RazorpaySubscriptionRequest, RazorpaySubscriptionCancelRequest, RazorpayRefundRequest, ChallengeAssessmentRequest
from app.catalog import RESOURCE_TYPES, STARTER_COURSES, STARTER_CHALLENGES, AGENTS
from app.security import require_local_access, reject_secret_fields, SlidingWindowRateLimiter, validate_production_settings, consume_shared_rate_limit
from app.services import make_chat_reply, generate_lesson, generate_daily_items, build_mission_plan, model_mission_plan, run_local_workflow, calculate_analytics, utc_iso, retrieve_memories, adaptive_tutor_feedback, model_tutor_feedback, model_chat_reply
from app.analytics import growth_insights
from app.intelligence import technology_intelligence
from app.sandbox import run_python, SandboxUnavailable, SandboxInputError
from app.integrations import create_github_authorization, complete_github_authorization, publish_github_file, create_razorpay_order, create_razorpay_subscription, cancel_razorpay_subscription, create_razorpay_refund, verify_razorpay_signature, verify_razorpay_webhook_signature, fetch_razorpay_payment, create_social_authorization, complete_social_authorization, social_integration_status, disconnect_integration
from app.academy import seed_academy, tree as academy_tree, get_node as academy_get_node, node_view as academy_node_view, complete_stage as academy_complete_stage, submit_project as academy_submit_project, review_project as academy_review_project, verify_engineering_assessment as academy_verify_assessment, journey_markdown
from app.character_studio.routes import router as character_studio_router
from app.engineering_routes import router as engineering_arena_router
from app.academy_workflows import router as academy_workflows_router
from app.agent_runtime import router as agent_runtime_router
from app.productivity import router as productivity_router
from app.incident_lab import router as incident_lab_router
from app.knowledge_library import router as knowledge_library_router
from app.academy_intelligence import router as academy_intelligence_router
from app.academy_content import router as academy_content_router
from app.academy_evidence import router as academy_evidence_router
from app.academy_performance import router as academy_performance_router
from app.academy_generation import router as academy_generation_router
from app.intelligence_hub import router as intelligence_hub_router
from app.daily_os_intelligence import router as daily_os_intelligence_router, emit_activity_event
from app.daily_os_ml import router as daily_os_ml_router
from app.auth_routes import router as auth_router
from app.business_intelligence import router as business_router
from app.personal_analytics import router as personal_analytics_router
from app.proactive import router as proactive_router
from app.companion_intelligence import seed_companion_knowledge
from app.security_ops import router as security_ops_router
import logging
import uuid
import hashlib
import re

def serialize(row):
    return {"id":row.id,"type":row.resource_type,"title":row.title,"status":row.status,"payload":row.payload,"created_at":row.created_at.isoformat() if row.created_at else None,"updated_at":row.updated_at.isoformat() if row.updated_at else None}

def seed_data(db: Session):
    """Idempotently seed each catalog independently; partial databases still heal."""
    existing = {(row.resource_type, row.title) for row in db.scalars(select(Resource)).all()}
    for title, modules in STARTER_COURSES:
        if ("course", title) not in existing:
            db.add(Resource(resource_type="course",title=title,payload={"modules":modules,"level":"beginner-to-advanced","description":"Structured course path with lessons, practice and deliverables."}))
    for title, description, difficulty, category in STARTER_CHALLENGES:
        if ("challenge", title) not in existing:
            db.add(Resource(resource_type="challenge",title=title,payload={"description":description,"difficulty":difficulty,"category":category,"safe_execution":False}))
    if not any(kind == "feed_item" for kind, _ in existing):
        for item in generate_daily_items(): db.add(Resource(resource_type="feed_item",title=item["title"],payload=item))
    for platform in ["YouTube","Instagram","LinkedIn","GitHub","Google"]:
        if ("integration", platform) not in existing:
            db.add(Resource(resource_type="integration",title=platform,payload={"platform":platform,"status":"not_connected","credential_state":"not_configured","capabilities":["draft","schedule","sync"]}))
    db.commit()

logger = logging.getLogger("companion.scheduler")
security_logger = logging.getLogger("companion.security")

async def scheduler_loop():
    # All private work is performed under one explicit tenant context at a time.
    last_maintenance_date = None
    while True:
        try:
            with SessionLocal() as db:
                now_dt = datetime.now(timezone.utc)
                if last_maintenance_date != now_dt.date():
                    from app.daily_os_intelligence import purge_expired_activity_events
                    purge_expired_activity_events(db, now=now_dt)
                    db.execute(delete(RateLimitBucket).where(RateLimitBucket.window_started_at < now_dt - timedelta(days=2)))
                    last_maintenance_date = now_dt.date()
                    db.commit()
                from app.models import UserIdentity
                principals = db.scalars(select(UserIdentity).where(UserIdentity.is_active.is_(True))).all()
                for identity in principals:
                    db.info["principal_id"] = identity.id
                    from app.proactive import process_due_notifications
                    process_due_notifications(db, identity.id, now_dt)
                    db.commit()
                    db.info.pop("principal_id", None)
        except Exception:
            logger.exception("Proactive scheduler iteration failed")
            try:
                db.info.pop("principal_id", None)
            except Exception:
                pass
        await asyncio.sleep(max(15, settings.scheduler_interval_seconds))

@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_production_settings(settings)
    # Alembic is the sole schema authority in every environment. Running the
    # versioned chain at startup also upgrades existing local installations.
    alembic_config = AlembicConfig(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    alembic_command.upgrade(alembic_config, "head")
    with SessionLocal() as db:
        seed_data(db)  # Platform catalogue remains ownerless and read-only.
        seed_companion_knowledge(db)  # Versioned skills, communication and copilot playbooks enter the RAG corpus.
        # Academy paths and skill progress are learner-owned records. Seed the
        # legacy local principal explicitly; provisioning seeds every new user.
        db.info["principal_id"] = "local"
        try:
            seed_academy(db)
            from app.bootstrap import seed_personal_workspace
            seed_personal_workspace(db, "local")
        finally:
            db.info.pop("principal_id", None)
        # Recover every tenant's interrupted media jobs explicitly. The local
        # principal context must not hide jobs belonging to provisioned learners.
        from app.character_studio.service import recover_interrupted_render_jobs
        from app.models import UserIdentity
        principals = db.scalars(select(UserIdentity)).all()
        for identity in principals:
            db.info["principal_id"] = identity.id
            try:
                recover_interrupted_render_jobs(db)
            finally:
                db.info.pop("principal_id", None)
    task=asyncio.create_task(scheduler_loop()) if settings.scheduler_enabled else None
    yield
    if task: task.cancel()

app=FastAPI(title=settings.app_name,version="1.0.0",lifespan=lifespan)
app.include_router(character_studio_router)
app.include_router(engineering_arena_router)
app.include_router(academy_workflows_router)
app.include_router(agent_runtime_router)
app.include_router(productivity_router)
app.include_router(incident_lab_router)
app.include_router(knowledge_library_router)
app.include_router(academy_intelligence_router)
app.include_router(academy_content_router)
app.include_router(academy_evidence_router)
app.include_router(academy_performance_router)
app.include_router(academy_generation_router)
app.include_router(intelligence_hub_router)
app.include_router(daily_os_intelligence_router)
app.include_router(daily_os_ml_router)
app.include_router(auth_router)
app.include_router(business_router)
app.include_router(personal_analytics_router)
app.include_router(proactive_router)
app.include_router(security_ops_router)
app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_credentials=False,allow_methods=["GET","POST","PUT","PATCH","DELETE"],allow_headers=["Authorization","Content-Type","X-Request-ID"],expose_headers=["Content-Disposition","X-Request-ID"])
app.add_middleware(RequestSizeLimitMiddleware,max_bytes=settings.max_request_bytes,upload_max_bytes=settings.max_upload_bytes,media_upload_max_bytes=settings.max_media_upload_bytes)

MANAGED_RESOURCE_TYPES={"task","content_draft","knowledge_document","knowledge_quiz","incident_session","media_job","agent_tool_execution","workspace","learning_path","skill","academy_project","integration_secret","oauth_state","payment_event","webhook_event","skill_refresh","agent_plan","course","lesson","lesson_progress","learner_profile","learner_goal","activity_event","daily_recommendation","character_asset","business_invoice"}
if settings.environment.lower()=="production":
    app.add_middleware(HTTPSRedirectMiddleware)
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=settings.allowed_hosts)
_rate_limiter = SlidingWindowRateLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds)


def _security_error_response(detail: str, status_code: int, request_id: str, retry_after: str | None = None):
    response = JSONResponse({"detail": detail}, status_code=status_code)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    if retry_after:
        response.headers["Retry-After"] = retry_after
    if settings.environment.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

@app.middleware("http")
async def security_boundary_middleware(request: Request, call_next):
    """Enforce request bounds and attach a correlation ID to each response."""
    supplied_request_id = request.headers.get("x-request-id", "")
    request_id = supplied_request_id if re.fullmatch(r"[A-Za-z0-9._:-]{1,80}", supplied_request_id) else uuid.uuid4().hex
    request.state.request_id = request_id
    length = request.headers.get("content-length")
    if length:
        try:
            is_knowledge_upload=request.method=="POST" and request.url.path=="/api/v1/academy/knowledge"
            is_media_upload=request.method=="POST" and request.url.path.startswith("/api/v1/productivity/creator/drafts/") and request.url.path.endswith("/publish-youtube")
            request_limit=settings.max_media_upload_bytes if is_media_upload else settings.max_upload_bytes if is_knowledge_upload else settings.max_request_bytes
            if int(length) < 0: return _security_error_response("Invalid Content-Length header.",400,request_id)
            if int(length) > request_limit:
                return _security_error_response("Request body exceeds configured size limit.",413,request_id)
        except ValueError:
            return _security_error_response("Invalid Content-Length header.",400,request_id)
    client = request.client.host if request.client else "unknown"
    # CORS preflights are browser protocol negotiation, not application API
    # operations. Counting them against the abuse limiter can exhaust a
    # client's quota before the actual GET/POST reaches the endpoint.
    is_cors_preflight = request.method == "OPTIONS" and bool(request.headers.get("access-control-request-method"))
    if request.url.path not in {"/health", "/ready"} and not is_cors_preflight:
        try:
            if settings.environment.lower() == "production":
                allowed = consume_shared_rate_limit(client, settings.rate_limit_requests, settings.rate_limit_window_seconds)
            else:
                allowed = _rate_limiter.allow(client)
        except Exception:
            security_logger.exception("Shared rate limiter is unavailable")
            return _security_error_response("Request protection is temporarily unavailable.",503,request_id)
        if not allowed:
            return _security_error_response("Rate limit exceeded. Retry later.",429,request_id,str(settings.rate_limit_window_seconds))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
    response.headers["Cross-Origin-Resource-Policy"] = "same-site"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    if settings.environment.lower() == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and request.url.path.startswith("/api/v1/"):
        try:
            with SessionLocal() as audit_db:
                audit_db.add(SecurityAuditEvent(owner_id=getattr(request.state, "principal_id", None),
                    request_id=request_id, method=request.method, route=request.url.path[:180],
                    status_code=response.status_code, client_fingerprint=hashlib.sha256(client.encode("utf-8")).hexdigest(),
                    created_at=datetime.now(timezone.utc)))
                audit_db.commit()
        except IntegrityError:
            security_logger.warning("Duplicate request ID suppressed in security audit log")
        except Exception:
            security_logger.exception("Unable to persist security audit event")
    return response

@app.get("/health")
def health(): return {"status":"ok","app":settings.app_name,"timestamp":utc_iso()}

@app.get("/ready")
def ready():
    from app.security_ops import readiness_status
    return readiness_status()

@app.get("/api/v1/status")
def status(_=Depends(require_local_access)):
    return {"product":"Companion OS — Personal Growth Edition","mode":"single-user-local-first","phases":22,"external_credentials_required":["oauth","cloud_ai","payments","live_avatar"]}

@app.get("/api/v1/resources/{resource_type}")
def list_resources(resource_type:str,limit:int=100,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if resource_type not in RESOURCE_TYPES: raise HTTPException(404,"Unknown resource type")
    rows=db.scalars(select(Resource).where(Resource.resource_type==resource_type).order_by(Resource.updated_at.desc()).limit(min(limit,250))).all()
    return [serialize(row) for row in rows]

@app.post("/api/v1/resources/{resource_type}")
def create_resource(resource_type:str,body:ResourceCreate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if resource_type not in RESOURCE_TYPES: raise HTTPException(404,"Unknown resource type")
    if resource_type in MANAGED_RESOURCE_TYPES: raise HTTPException(409, "Use the dedicated domain API to preserve resource invariants.")
    reject_secret_fields(body.payload)
    row=Resource(resource_type=resource_type,title=body.title,status=body.status,payload=body.payload)
    db.add(row); db.commit(); db.refresh(row)
    return serialize(row)

@app.patch("/api/v1/resources/{resource_type}/{resource_id}")
def update_resource(resource_type:str,resource_id:int,body:ResourceUpdate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if resource_type in MANAGED_RESOURCE_TYPES: raise HTTPException(409, "Use the dedicated domain API to preserve resource invariants.")
    row=db.get(Resource,resource_id)
    if not row or row.resource_type!=resource_type: raise HTTPException(404,"Resource not found")
    if row.owner_id is None and resource_type in SHARED_RESOURCE_TYPES:
        raise HTTPException(409,"Shared catalogue resources are read-only.")
    data=body.model_dump(exclude_unset=True)
    if "payload" in data: reject_secret_fields(data["payload"])
    for key,value in data.items(): setattr(row,key,value)
    db.commit(); db.refresh(row)
    return serialize(row)

@app.delete("/api/v1/resources/{resource_type}/{resource_id}")
def delete_resource(resource_type:str,resource_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if resource_type in MANAGED_RESOURCE_TYPES: raise HTTPException(409, "Use the dedicated domain API to manage this resource type.")
    row=db.get(Resource,resource_id)
    if not row or row.resource_type!=resource_type: raise HTTPException(404,"Resource not found")
    if row.owner_id is None and resource_type in SHARED_RESOURCE_TYPES:
        raise HTTPException(409,"Shared catalogue resources are read-only.")
    db.delete(row); db.commit()
    return {"deleted":True,"id":resource_id}

@app.post("/api/v1/kernel/chat")
def chat(body:ChatRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    conversation=db.get(Conversation,body.conversation_id) if body.conversation_id else None
    if body.conversation_id and not conversation: raise HTTPException(404,"Conversation not found")
    if not conversation:
        conversation=Conversation(title=body.message[:72]); db.add(conversation); db.flush()
    db.add(Message(conversation_id=conversation.id,role="user",content=body.message))
    db.flush()
    history_rows=db.scalars(select(Message).where(Message.conversation_id==conversation.id).order_by(Message.id.desc()).limit(11)).all()
    history=[{"role":row.role,"content":row.content[:4000]} for row in reversed(history_rows[1:])]
    from app.llm import model_is_configured, ModelProviderError
    try:
        result=model_chat_reply(db,body.message,history) if model_is_configured() else make_chat_reply(db,body.message,history)
    except (ModelProviderError,ValueError) as exc:
        db.rollback()
        raise HTTPException(502,str(exc))
    db.add(Message(conversation_id=conversation.id,role="assistant",content=result["reply"],metadata_json={"intent":result["intent"],"entities":result["entities"],"knowledge_sources":result.get("knowledge_sources",[]),"response_mode":result.get("response_mode","deterministic-local")}))
    conversation.updated_at=datetime.now(timezone.utc); db.commit()
    return {"conversation_id":conversation.id,**result}

@app.get("/api/v1/kernel/conversations")
def conversations(db:Session=Depends(get_db),_=Depends(require_local_access)):
    rows=db.scalars(select(Conversation).order_by(Conversation.updated_at.desc()).limit(100)).all()
    return [{"id":r.id,"title":r.title,"updated_at":r.updated_at.isoformat()} for r in rows]

@app.get("/api/v1/kernel/conversations/{conversation_id}")
def conversation_detail(conversation_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.get(Conversation,conversation_id)
    if not row: raise HTTPException(404,"Conversation not found")
    return {"id":row.id,"title":row.title,"messages":[{"id":m.id,"role":m.role,"content":m.content,"created_at":m.created_at.isoformat()} for m in row.messages]}

@app.get("/api/v1/memory")
def list_memories(limit:int=100,db:Session=Depends(get_db),_=Depends(require_local_access)):
    rows=db.scalars(select(Memory).order_by(Memory.created_at.desc()).limit(min(max(limit,1),250))).all()
    return [{"id":r.id,"category":r.category,"content":r.content,"importance":r.importance,"tags":r.tags or [],"source_type":r.source_type,"source_ref":r.source_ref,"confidence":r.confidence,"created_at":r.created_at.isoformat(),"updated_at":r.updated_at.isoformat() if r.updated_at else None} for r in rows]

@app.post("/api/v1/memory")
def create_memory(body:MemoryCreate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    normalized=" ".join(body.content.casefold().split())
    existing=db.scalars(select(Memory).where(Memory.category==body.category).order_by(Memory.created_at.desc()).limit(500)).all()
    duplicate=next((row for row in existing if " ".join(row.content.casefold().split())==normalized),None)
    if duplicate:
        duplicate.importance=max(duplicate.importance,body.importance)
        duplicate.tags=list(dict.fromkeys([*(duplicate.tags or []),*(tag.strip()[:64] for tag in body.tags if tag.strip())]))[:30]
        if body.source_ref and not duplicate.source_ref:
            duplicate.source_ref=body.source_ref.strip()[:240]
        db.commit();db.refresh(duplicate);row=duplicate;created=False
    else:
        row=Memory(category=body.category,content=body.content.strip(),importance=body.importance,tags=list(dict.fromkeys(t.strip()[:64] for t in body.tags if t.strip()))[:30],source_type="user_explicit",source_ref=body.source_ref.strip()[:240] if body.source_ref else None,confidence=1.0)
        db.add(row);db.commit();db.refresh(row);created=True
    return {"id":row.id,"category":row.category,"content":row.content,"importance":row.importance,"tags":row.tags,"source_type":row.source_type,"source_ref":row.source_ref,"confidence":row.confidence,"created_at":row.created_at.isoformat(),"updated_at":row.updated_at.isoformat() if row.updated_at else None,"created":created}

@app.patch("/api/v1/memory/{memory_id}")
def update_memory(memory_id:int,body:MemoryUpdate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.get(Memory,memory_id)
    if not row: raise HTTPException(404,"Memory not found")
    data=body.model_dump(exclude_unset=True)
    if "content" in data: data["content"]=data["content"].strip()
    if "tags" in data: data["tags"]=list(dict.fromkeys(t.strip()[:64] for t in data["tags"] if t.strip()))[:30]
    if "source_ref" in data and data["source_ref"] is not None: data["source_ref"]=data["source_ref"].strip()[:240] or None
    for key,value in data.items(): setattr(row,key,value)
    db.commit();db.refresh(row)
    return {"id":row.id,"category":row.category,"content":row.content,"importance":row.importance,"tags":row.tags,"source_type":row.source_type,"source_ref":row.source_ref,"confidence":row.confidence,"updated_at":row.updated_at.isoformat() if row.updated_at else None}

@app.delete("/api/v1/memory/{memory_id}")
def delete_memory(memory_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.get(Memory,memory_id)
    if not row: raise HTTPException(404,"Memory not found")
    db.delete(row);db.commit()
    return {"deleted":True,"id":memory_id}

@app.get("/api/v1/memory/search")
def search_memory(q:str,limit:int=5,db:Session=Depends(get_db),_=Depends(require_local_access)): return retrieve_memories(db,q,limit)

@app.get("/api/v1/agents")
def agents(_=Depends(require_local_access)): return [{"key":k,**v,"runtime":"local-bounded","status":"available"} for k,v in AGENTS.items()]

@app.post("/api/v1/missions")
def create_mission(body:MissionRequest,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    from app.llm import model_is_configured, ModelProviderError
    try:
        plan=model_mission_plan(body.title,body.objective,body.mode) if model_is_configured() else build_mission_plan(body.title,body.objective,body.mode)
    except (ModelProviderError,ValueError) as exc:
        raise HTTPException(502,str(exc))
    workflow=Workflow(owner_id=principal["user_id"],title=body.title,objective=body.objective,plan=plan,status="queued"); db.add(workflow); db.flush()
    emit_activity_event(db, owner_id=principal["user_id"], source="companion", activity_type="planning",
                        action="mission_created", outcome="started",
                        evidence_ref=f"mission:{workflow.id}",
                        idempotency_key=f"mission:{workflow.id}:created")
    for item in plan: db.add(WorkflowStep(workflow_id=workflow.id,sequence=item["sequence"],agent_key=item["agent"],instruction=item["instruction"]))
    db.commit(); db.refresh(workflow)
    return {"id":workflow.id,"title":workflow.title,"status":workflow.status,"plan":plan}

@app.post("/api/v1/missions/{mission_id}/run")
def run_mission(mission_id:int,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    workflow=db.scalar(select(Workflow).where(Workflow.id==mission_id,Workflow.owner_id==principal["user_id"]))
    if not workflow: raise HTTPException(404,"Mission not found")
    if workflow.status!="completed":
        run_local_workflow(db,workflow)
        if workflow.status == "completed":
            emit_activity_event(db, owner_id=principal["user_id"], source="companion", activity_type="planning",
                                action="mission_completed", outcome="completed",
                                evidence_ref=f"mission:{workflow.id}",
                                idempotency_key=f"mission:{workflow.id}:completed")
        db.commit()
    return {"id":workflow.id,"status":workflow.status,"result":workflow.result}

@app.get("/api/v1/missions/{mission_id}")
def mission_detail(mission_id:int,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    workflow=db.scalar(select(Workflow).where(Workflow.id==mission_id,Workflow.owner_id==principal["user_id"]))
    if not workflow: raise HTTPException(404,"Mission not found")
    steps=db.scalars(select(WorkflowStep).where(WorkflowStep.workflow_id==mission_id).order_by(WorkflowStep.sequence)).all()
    return {"id":workflow.id,"title":workflow.title,"objective":workflow.objective,"status":workflow.status,
            "plan":workflow.plan,"result":workflow.result,
            "steps":[{"sequence":step.sequence,"agent":step.agent_key,"instruction":step.instruction,
                      "status":step.status,"output":step.output} for step in steps]}

@app.get("/api/v1/missions")
def list_missions(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    rows=db.scalars(select(Workflow).where(Workflow.owner_id==principal["user_id"]).order_by(Workflow.created_at.desc()).limit(100)).all()
    return [{"id":r.id,"title":r.title,"objective":r.objective,"status":r.status,"plan":r.plan,"result":r.result} for r in rows]

@app.get("/api/v1/academy/paths")
def academy_paths(db:Session=Depends(get_db),_=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="learning_path").order_by(Resource.id)).all()
    return [{"id":r.id,"title":r.title,"description":r.payload.get("description"),"node_count":len(r.payload.get("node_ids",[]))} for r in rows]

@app.get("/api/v1/academy/paths/{path_id}")
def academy_path(path_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: return academy_tree(db,path_id)
    except ValueError as exc: raise HTTPException(404,str(exc))

@app.get("/api/v1/academy/skills/{skill_id}")
def academy_skill(skill_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try:
        node=academy_get_node(db,skill_id)
        return {**academy_node_view(node),"stage_content":node.payload.get("stage_content",{}),"evidence":node.payload.get("evidence",[]),"submission":node.payload.get("submission"),"generated_by":node.payload.get("generated_by"),"generation_mode":node.payload.get("generation_mode"),"source_document_id":node.payload.get("source_document_id"),"source_excerpt":node.payload.get("source_excerpt")}
    except ValueError as exc: raise HTTPException(404,str(exc))

@app.post("/api/v1/academy/skills/{skill_id}/stages/{stage}/complete")
def academy_stage_complete(skill_id:int,stage:str,body:AcademyStageEvidence,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try:
        node=academy_get_node(db,skill_id)
        return academy_complete_stage(db,node,stage,body.evidence)
    except ValueError as exc: raise HTTPException(400,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))

@app.post("/api/v1/academy/skills/{skill_id}/assess")
def academy_verify_skill_assessment(skill_id:int,body:AcademyAssessmentRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try:
        node=academy_get_node(db,skill_id)
        return academy_verify_assessment(db,node,body.problem_id)
    except ValueError as exc: raise HTTPException(400,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))

@app.post("/api/v1/academy/skills/{skill_id}/submit")
def academy_submit(skill_id:int,body:AcademyProjectSubmission,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try:
        node=academy_get_node(db,skill_id)
        return academy_submit_project(db,node,body.repository_url,body.summary,body.files)
    except ValueError as exc: raise HTTPException(400,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))

@app.post("/api/v1/academy/skills/{skill_id}/review")
def academy_review(skill_id:int,body:AcademyProjectReview,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try:
        node=academy_get_node(db,skill_id)
        return academy_review_project(db,node,body.scores,body.notes)
    except ValueError as exc: raise HTTPException(400,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))

@app.get("/api/v1/academy/journey.md")
def academy_journey(db:Session=Depends(get_db),_=Depends(require_local_access)):
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(journey_markdown(db),media_type="text/markdown")

@app.post("/api/v1/academy/generate-lesson")
def academy_generate_lesson(course_title:str,lesson_title:str,course_id:int|None=None,db:Session=Depends(get_db),_=Depends(require_local_access)):
    from app.academy_content import course_row, lessons_for
    if len(course_title.strip()) < 3 or len(lesson_title.strip()) < 3:
        raise HTTPException(422,"Course and lesson titles must contain at least three non-whitespace characters")
    course = course_row(db, course_id) if course_id is not None else db.scalar(select(Resource).where(Resource.resource_type=="course",Resource.title==course_title.strip()))
    if course is None:
        course = Resource(resource_type="course",title=course_title.strip()[:180],status="active",payload={"description":"Generated Academy course.","level":"beginner-to-advanced","tags":["generated"],"version":1,"created_at":utc_iso(),"updated_at":utc_iso()})
        db.add(course); db.flush()
    if any(item.title.casefold()==lesson_title.strip().casefold() for item in lessons_for(db,course.id)):
        raise HTTPException(409,"A lesson with this title already exists in the course")
    generated=generate_lesson(course.title,lesson_title)
    existing=lessons_for(db,course.id)
    stamp=utc_iso()
    payload={"course_id":course.id,"order":max((int(item.payload.get("order",0)) for item in existing),default=-1)+1,
             "objectives":generated["objectives"],"prerequisites":generated["prerequisites"],"explanation":generated["explanation"],
             "examples":[generated["example"]],"practice_questions":generated["practice"],"hints":[item.get("hint","") for item in generated["practice"] if item.get("hint")],
             "references":generated["references"],"difficulty":generated["difficulty"],"estimated_minutes":20,
             "version":generated["version"],"generated_at":generated["generated_at"],"created_at":stamp,"updated_at":stamp,"generation_mode":generated["generation_mode"]}
    row=Resource(resource_type="lesson",title=lesson_title.strip()[:180],status="active",payload=payload);db.add(row)
    # Generated lessons are private to the requesting learner. Shared catalogue
    # courses remain immutable and must not be dirtied by learner-specific content.
    if course.owner_id is not None:
        course.payload={**course.payload,"updated_at":stamp}
    db.commit();db.refresh(row)
    return serialize(row)

@app.post("/api/v1/daily/generate")
def daily_generate(db:Session=Depends(get_db),_=Depends(require_local_access)):
    today=datetime.now().date().isoformat()
    existing=db.scalars(select(Resource).where(Resource.resource_type=="feed_item")).all()
    today_rows=[r for r in existing if r.payload.get("date")==today]
    if today_rows: return [serialize(r) for r in today_rows]
    rows=[]
    for item in generate_daily_items(today):
        row=Resource(resource_type="feed_item",title=item["title"],payload=item); db.add(row); rows.append(row)
    db.commit()
    return [serialize(r) for r in rows]

@app.get("/api/v1/analytics")
def analytics(db:Session=Depends(get_db),_=Depends(require_local_access)):
    return {**calculate_analytics(db), "growth": growth_insights(db)}

@app.get("/api/v1/analytics/growth")
def analytics_growth(db:Session=Depends(get_db),_=Depends(require_local_access)):
    return growth_insights(db)

@app.get("/api/v1/intelligence/technology")
def intelligence_technology(refresh:bool=False,db:Session=Depends(get_db),_=Depends(require_local_access)):
    return technology_intelligence(db, refresh)

@app.get("/api/v1/integrations/github/connect")
def github_connect(db:Session=Depends(get_db),_=Depends(require_local_access)):
    return create_github_authorization(db)

@app.get("/api/v1/integrations/github/callback")
def github_callback(code:str,state:str,db:Session=Depends(get_db)):
    complete_github_authorization(db,code,state)
    return RedirectResponse(settings.github_success_url, status_code=303)

@app.get("/api/v1/integrations/github/status")
def github_status(db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.scalar(select(Resource).where(Resource.resource_type=="integration_secret",Resource.title=="github-token",Resource.status=="connected"))
    return {"connected":bool(row),"account":row.payload.get("account") if row else None,"scopes":row.payload.get("scopes",[]) if row else []}

@app.post("/api/v1/integrations/github/publish-journey")
def github_publish_journey(body:GitHubPublishRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if not body.confirm_publish: raise HTTPException(400,"Explicit confirmation is required before publishing to GitHub.")
    return publish_github_file(db,body.owner,body.repository,body.path,journey_markdown(db))

@app.get("/api/v1/integrations/{provider}/connect")
def social_connect(provider:str,db:Session=Depends(get_db),_=Depends(require_local_access)):
    return create_social_authorization(db,provider)

@app.get("/api/v1/integrations/{provider}/callback")
def social_callback(provider:str,code:str,state:str,db:Session=Depends(get_db)):
    complete_social_authorization(db,provider,code,state)
    separator="&" if "?" in settings.social_success_url else "?"
    return RedirectResponse(settings.social_success_url+separator+urlencode({"provider":provider,"connected":"1"}),status_code=303)

@app.get("/api/v1/integrations/{provider}/status")
def social_status(provider:str,db:Session=Depends(get_db),_=Depends(require_local_access)):
    return social_integration_status(db,provider)

@app.delete("/api/v1/integrations/{provider}/disconnect")
def integration_disconnect(provider: str, db: Session = Depends(get_db), _=Depends(require_local_access)):
    return disconnect_integration(db, provider)

@app.get("/api/v1/payments/razorpay/orders")
def razorpay_orders(db:Session=Depends(get_db),_=Depends(require_local_access)):
    from app.models import PaymentRefundRequest
    from app.payments import OUTSTANDING_REFUND_STATES
    rows=db.scalars(select(Resource).where(Resource.resource_type=="payment").order_by(Resource.updated_at.desc()).limit(100)).all()
    if not rows:
        return []
    requests=db.scalars(select(PaymentRefundRequest).where(
        PaymentRefundRequest.payment_resource_id.in_([row.id for row in rows]),
        PaymentRefundRequest.status.in_(OUTSTANDING_REFUND_STATES),
    )).all()
    requests_by_payment={}
    all_requests=db.scalars(select(PaymentRefundRequest).where(
        PaymentRefundRequest.payment_resource_id.in_([row.id for row in rows]),
    )).all()
    for item in requests:
        requests_by_payment.setdefault(item.payment_resource_id,[]).append(item)
    all_by_payment={}
    for item in all_requests:
        all_by_payment.setdefault(item.payment_resource_id,[]).append(item)
    result=[]
    for row in rows:
        row_requests=all_by_payment.get(row.id,[])
        outstanding=sum(item.amount_minor for item in requests_by_payment.get(row.id,[]))
        known_provider_ids={item.provider_refund_id for item in row_requests if item.provider_refund_id}
        known_keys={item.idempotency_key for item in row_requests}
        legacy_reserved=sum(
            int(item.get("amount",0) or 0)
            for item in row.payload.get("refunds",[])
            if item.get("status") in {"requested","created","pending","unknown"}
            and item.get("refund_id") not in known_provider_ids
            and item.get("idempotency_key") not in known_keys
        )
        refunded=int(row.payload.get("refunded_amount",0))
        reserved=outstanding+legacy_reserved
        total=int(row.payload.get("amount",0))
        result.append({
            "id":row.id,"order_id":row.payload.get("order_id"),"title":row.title,"status":row.status,
            "amount":total,"currency":row.payload.get("currency","INR"),
            "payment_status":row.payload.get("payment_status"),"refunded_amount":refunded,
            "reserved_refund_amount":reserved,"remaining_amount":max(0,total-refunded-reserved),
        })
    return result

@app.post("/api/v1/payments/razorpay/orders")
def razorpay_order(body:RazorpayOrderRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    order=create_razorpay_order(body.amount_inr,body.description)
    db.add(Resource(resource_type="payment",title=body.description,status="pending",payload={"provider":"razorpay","order_id":order["id"],"amount":order["amount"],"currency":order["currency"],"payment_status":"created"}))
    db.commit()
    return order

@app.post("/api/v1/payments/razorpay/subscriptions")
def razorpay_subscription(body:RazorpaySubscriptionRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    result=create_razorpay_subscription(body.plan_id,body.total_count,body.quantity,body.customer_notify)
    db.add(Resource(resource_type="payment_subscription",title=result["id"],status=result.get("status","created"),
        payload={"provider":"razorpay","subscription_id":result["id"],"plan_id":result.get("plan_id"),
                 "total_count":result.get("total_count"),"quantity":body.quantity,"short_url":result.get("short_url"),"subscription_status":result.get("status","created")}))
    db.commit()
    return result

@app.post("/api/v1/payments/razorpay/subscriptions/{subscription_id}/cancel")
def razorpay_subscription_cancel(subscription_id:str,body:RazorpaySubscriptionCancelRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if not body.confirm_cancel:
        raise HTTPException(400,"Explicit confirmation is required before cancelling a subscription.")
    rows=db.scalars(select(Resource).where(Resource.resource_type=="payment_subscription")).all()
    row=next((item for item in rows if item.payload.get("subscription_id")==subscription_id),None)
    if not row: raise HTTPException(404,"Subscription not found.")
    if row.status in {"cancelled","completed"}: raise HTTPException(409,"Subscription is already in a terminal state.")
    result=cancel_razorpay_subscription(subscription_id,body.cancel_at_cycle_end)
    row.status=result["status"]
    row.payload={**row.payload,"subscription_status":result["status"],"cancel_at_cycle_end":body.cancel_at_cycle_end}
    db.commit()
    return result

@app.get("/api/v1/payments/razorpay/subscriptions")
def razorpay_subscriptions(db:Session=Depends(get_db),_=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="payment_subscription").order_by(Resource.updated_at.desc()).limit(100)).all()
    return [{"id":row.id,"subscription_id":row.payload.get("subscription_id"),"plan_id":row.payload.get("plan_id"),
             "status":row.status,"payload":row.payload} for row in rows]

@app.post("/api/v1/payments/razorpay/verify")
def razorpay_verify(body:RazorpayVerifyRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.scalar(select(Resource).where(
        Resource.resource_type=="payment",
        Resource.payload["order_id"].as_string()==body.order_id,
    ).with_for_update())
    if not row: raise HTTPException(404,"Payment order not found.")
    if not verify_razorpay_signature(body.order_id,body.payment_id,body.signature): raise HTTPException(400,"Payment signature verification failed.")
    current_payment_status=row.payload.get("payment_status")
    if current_payment_status in {"paid","partially_refunded","refunded"}:
        return {"verified":True,"status":current_payment_status,"idempotent":True}
    provider_state=fetch_razorpay_payment(body.payment_id,body.order_id)
    if provider_state.get("amount") != row.payload.get("amount") or provider_state.get("currency") != "INR":
        raise HTTPException(400,"Captured payment amount or currency does not match the local order.")
    if not provider_state["captured"]:
        row.payload={**row.payload,"payment_id":body.payment_id,"payment_status":provider_state["status"]};db.commit()
        return {"verified":True,"status":provider_state["status"],"captured":False}
    refunded=int(row.payload.get("refunded_amount",0))
    total=int(row.payload.get("amount",0))
    reconciled_status="refunded" if refunded>=total and refunded>0 else "partially_refunded" if refunded>0 else "paid"
    row.payload={**row.payload,"payment_id":body.payment_id,"payment_status":reconciled_status,"verified_at":utc_iso()}
    row.status=reconciled_status if refunded>0 else "completed"
    if row.owner_id:
        ledger = db.scalar(select(BusinessLedgerEntry).where(BusinessLedgerEntry.source == "razorpay", BusinessLedgerEntry.external_ref == body.payment_id))
        if not ledger:
            db.add(BusinessLedgerEntry(owner_id=row.owner_id, entry_type="income", amount_minor=int(provider_state["amount"]),
                currency="INR", category="payment", description=row.title[:240], source="razorpay",
                external_ref=body.payment_id, occurred_at=datetime.now(timezone.utc)))
    db.commit()
    return {"verified":True,"status":"paid","idempotent":False}

@app.post("/api/v1/payments/razorpay/{order_id}/refunds")
def razorpay_refund(order_id: str, body: RazorpayRefundRequest, db: Session = Depends(get_db),
                    principal=Depends(require_local_access)):
    if not body.confirm_refund:
        raise HTTPException(400, "Explicit confirmation is required before issuing a refund.")
    from app.payments import (
        reserve_refund_request, complete_refund_request,
        mark_refund_request_unknown, mark_refund_request_failed,
    )
    refund_request, payment_row, idempotent = reserve_refund_request(
        db,
        owner_id=principal["user_id"],
        order_id=order_id,
        idempotency_key=body.idempotency_key,
        amount_inr=body.amount_inr,
    )
    if idempotent:
        if refund_request.status == "failed":
            raise HTTPException(409, "This idempotency key refers to a failed refund. Use a new key after reviewing the failure.")
        return {
            "id": refund_request.provider_refund_id,
            "payment_id": refund_request.payment_id,
            "amount": refund_request.amount_minor,
            "status": refund_request.provider_status or refund_request.status,
            "request_id": refund_request.id,
            "idempotent": True,
            "reconciliation_required": refund_request.status in {"requested", "unknown", "review_required"},
        }

    try:
        result = create_razorpay_refund(
            refund_request.payment_id,
            refund_request.amount_minor,
            refund_request.idempotency_key,
        )
    except HTTPException as exc:
        # A missing credential or local validation failure is definitive. A 502
        # may mean the provider accepted the refund but the response was lost;
        # keep the reservation until a signed webhook/manual reconciliation.
        if exc.status_code in {422, 503}:
            mark_refund_request_failed(db, refund_request.id, provider_status=f"http_{exc.status_code}")
        else:
            mark_refund_request_unknown(db, refund_request.id, provider_status=f"http_{exc.status_code}")
        raise

    completed = complete_refund_request(db, refund_request.id, result)
    return {
        **result,
        "request_id": completed.id,
        "idempotent": False,
        "reconciliation_required": completed.status in {"requested", "unknown", "review_required"},
    }

@app.post("/api/v1/payments/razorpay/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    from app.models import PaymentRefundRequest

    raw_body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    event_id = request.headers.get("X-Razorpay-Event-Id", "")
    if not event_id or len(event_id) > 160:
        raise HTTPException(400, "A valid X-Razorpay-Event-Id header is required.")
    if not verify_razorpay_webhook_signature(raw_body, signature):
        raise HTTPException(400, "Razorpay webhook signature verification failed.")
    if db.get(PaymentWebhookEvent, event_id):
        return {"accepted": True, "idempotent": True, "event_id": event_id}

    try:
        event = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Webhook body must contain valid JSON.")
    if not isinstance(event, dict) or not isinstance(event.get("payload", {}), dict):
        raise HTTPException(400, "Webhook JSON must contain an event object and payload object.")

    event_type = event.get("event") or "unknown"
    payload = event["payload"]
    payment_payload = payload.get("payment", {})
    entity = payment_payload.get("entity", {}) if isinstance(payment_payload, dict) else {}
    if not isinstance(entity, dict):
        entity = {}
    subscription_payload = payload.get("subscription", {})
    subscription_entity = subscription_payload.get("entity", {}) if isinstance(subscription_payload, dict) else {}
    if not isinstance(subscription_entity, dict):
        subscription_entity = {}
    refund_payload = payload.get("refund", {})
    refund_entity = refund_payload.get("entity", {}) if isinstance(refund_payload, dict) else {}
    if not isinstance(refund_entity, dict):
        refund_entity = {}

    order_id = entity.get("order_id")
    payment_id = entity.get("id")
    subscription_id = subscription_entity.get("id")
    refund_id = refund_entity.get("id")
    refund_payment_id = refund_entity.get("payment_id")

    # Acquire locks in a consistent order before mutating any payment state.
    payment_row = None
    if order_id:
        payment_row = db.scalar(select(Resource).where(
            Resource.resource_type == "payment",
            Resource.payload["order_id"].as_string() == order_id,
        ).with_for_update())

    subscription_row = None
    if subscription_id:
        subscription_row = db.scalar(select(Resource).where(
            Resource.resource_type == "payment_subscription",
            Resource.payload["subscription_id"].as_string() == subscription_id,
        ).with_for_update())

    refund_row = None
    if refund_payment_id:
        refund_row = db.scalar(select(Resource).where(
            Resource.resource_type == "payment",
            Resource.payload["payment_id"].as_string() == refund_payment_id,
        ).with_for_update())

    # A duplicate delivery may have waited on one of the locked rows. Recheck
    # the event inbox only after the lock is held to prevent duplicate effects.
    if db.get(PaymentWebhookEvent, event_id):
        db.rollback()
        return {"accepted": True, "idempotent": True, "event_id": event_id}

    amount_matches = bool(
        payment_row
        and entity.get("amount") == payment_row.payload.get("amount")
        and entity.get("currency") == "INR"
    )
    if payment_row and event_type in {"payment.captured", "order.paid"} and amount_matches:
        refunded = int(payment_row.payload.get("refunded_amount", 0))
        total = int(payment_row.payload.get("amount", 0))
        reconciled_status = "refunded" if refunded >= total and refunded > 0 else "partially_refunded" if refunded > 0 else "paid"
        payment_row.payload = {
            **payment_row.payload,
            "payment_id": payment_id or payment_row.payload.get("payment_id"),
            "payment_status": reconciled_status,
            "webhook_verified": True,
            "webhook_event_id": event_id,
            "verified_at": utc_iso(),
        }
        payment_row.status = reconciled_status if refunded > 0 else "completed"
        if payment_row.owner_id and payment_id:
            ledger = db.scalar(select(BusinessLedgerEntry).where(
                BusinessLedgerEntry.owner_id == payment_row.owner_id,
                BusinessLedgerEntry.source == "razorpay",
                BusinessLedgerEntry.external_ref == payment_id,
            ))
            if not ledger:
                db.add(BusinessLedgerEntry(
                    owner_id=payment_row.owner_id,
                    entry_type="income",
                    amount_minor=int(entity["amount"]),
                    currency="INR",
                    category="payment",
                    description=payment_row.title[:240],
                    source="razorpay",
                    external_ref=payment_id,
                    occurred_at=datetime.now(timezone.utc),
                ))
    elif payment_row and event_type in {"payment.captured", "order.paid"}:
        payment_row.payload = {
            **payment_row.payload,
            "payment_id": payment_id,
            "payment_status": "amount_mismatch",
            "webhook_verified": True,
            "webhook_event_id": event_id,
        }
        payment_row.status = "review_required"
    elif payment_row and event_type == "payment.failed":
        if payment_row.payload.get("payment_status") not in {"paid", "partially_refunded", "refunded"}:
            payment_row.payload = {
                **payment_row.payload,
                "payment_id": payment_id,
                "payment_status": "failed",
                "webhook_verified": True,
                "webhook_event_id": event_id,
            }
            payment_row.status = "failed"

    subscription_status = {
        "subscription.activated": "active",
        "subscription.charged": "active",
        "subscription.pending": "pending",
        "subscription.halted": "halted",
        "subscription.cancelled": "cancelled",
        "subscription.completed": "completed",
        "subscription.paused": "paused",
        "subscription.resumed": "active",
    }.get(event_type)
    if subscription_row and subscription_status:
        subscription_row.status = subscription_status
        subscription_row.payload = {
            **subscription_row.payload,
            "subscription_status": subscription_status,
            "last_event": event_type,
            "current_start": subscription_entity.get("current_start"),
            "current_end": subscription_entity.get("current_end"),
            "charge_at": subscription_entity.get("charge_at"),
            "paid_count": subscription_entity.get("paid_count"),
            "remaining_count": subscription_entity.get("remaining_count"),
            "webhook_event_id": event_id,
        }
        if event_type == "subscription.charged" and payment_id and int(entity.get("amount", 0) or 0) > 0:
            currency = str(entity.get("currency", "INR")).upper()
            if len(currency) == 3 and subscription_row.owner_id:
                ledger = db.scalar(select(BusinessLedgerEntry).where(
                    BusinessLedgerEntry.owner_id == subscription_row.owner_id,
                    BusinessLedgerEntry.source == "razorpay_subscription",
                    BusinessLedgerEntry.external_ref == payment_id,
                ))
                if not ledger:
                    db.add(BusinessLedgerEntry(
                        owner_id=subscription_row.owner_id,
                        entry_type="income",
                        amount_minor=int(entity["amount"]),
                        currency=currency,
                        category="subscription",
                        description="Subscription charge " + str(subscription_id),
                        source="razorpay_subscription",
                        external_ref=payment_id,
                        occurred_at=datetime.now(timezone.utc),
                    ))

    refund_request = None
    if refund_row and refund_id:
        notes = refund_entity.get("notes", {})
        if not isinstance(notes, dict):
            notes = {}
        refund_idempotency_key = notes.get("companion_refund_idempotency_key")
        if refund_idempotency_key:
            refund_request = db.scalar(select(PaymentRefundRequest).where(
                PaymentRefundRequest.owner_id == refund_row.owner_id,
                PaymentRefundRequest.payment_resource_id == refund_row.id,
                PaymentRefundRequest.idempotency_key == refund_idempotency_key,
            ).with_for_update())
        if refund_request is None:
            refund_request = db.scalar(select(PaymentRefundRequest).where(
                PaymentRefundRequest.owner_id == refund_row.owner_id,
                PaymentRefundRequest.payment_resource_id == refund_row.id,
                PaymentRefundRequest.provider_refund_id == refund_id,
            ).with_for_update())
        if refund_request is None and event_type in {"refund.processed", "refund.failed"}:
            candidates = db.scalars(select(PaymentRefundRequest).where(
                PaymentRefundRequest.owner_id == refund_row.owner_id,
                PaymentRefundRequest.payment_resource_id == refund_row.id,
                PaymentRefundRequest.payment_id == refund_payment_id,
                PaymentRefundRequest.amount_minor == int(refund_entity.get("amount", 0) or 0),
                PaymentRefundRequest.status.in_(("requested", "pending", "unknown")),
            ).with_for_update()).all()
            if len(candidates) == 1:
                refund_request = candidates[0]

    if refund_row and event_type == "refund.processed" and refund_id:
        refund_amount = int(refund_entity.get("amount", -1))
        if refund_request is not None:
            if (
                refund_request.payment_id != refund_payment_id
                or refund_request.amount_minor != refund_amount
                or (refund_request.provider_refund_id and refund_request.provider_refund_id != refund_id)
            ):
                refund_request.status = "review_required"
                refund_request.provider_status = "mismatch"
                refund_row.status = "review_required"
                refund_row.payload = {
                    **refund_row.payload,
                    "payment_status": "refund_mismatch",
                    "last_refund_status": "mismatch",
                    "last_refund_id": refund_id,
                }
            else:
                refund_request.provider_refund_id = refund_id
                refund_request.provider_status = "processed"
                if refund_request.status != "processed":
                    refund_request.status = "processed"
                processed_ids = list(refund_row.payload.get("processed_refund_ids", []))
                refunded = int(refund_row.payload.get("refunded_amount", 0))
                if refund_id not in processed_ids:
                    refunded += refund_amount
                    processed_ids.append(refund_id)
                total = int(refund_row.payload.get("amount", 0))
                refund_status = "refunded" if refunded >= total else "partially_refunded"
                refund_records = list(refund_row.payload.get("refunds", []))
                refund_item = {
                    "refund_id": refund_id,
                    "idempotency_key": refund_request.idempotency_key,
                    "amount": refund_amount,
                    "status": "processed",
                }
                found = False
                for index, item in enumerate(refund_records):
                    if item.get("refund_id") == refund_id or item.get("idempotency_key") == refund_request.idempotency_key:
                        refund_records[index] = {**item, **refund_item}
                        found = True
                        break
                if not found:
                    refund_records.append(refund_item)
                refund_row.payload = {
                    **refund_row.payload,
                    "refunds": refund_records,
                    "refunded_amount": refunded,
                    "processed_refund_ids": processed_ids,
                    "payment_status": refund_status,
                    "last_refund_status": "processed",
                    "last_refund_id": refund_id,
                }
                refund_row.status = refund_status
        else:
            # Compatibility path for refunds created before durable reservations.
            refund_records = list(refund_row.payload.get("refunds", []))
            known_refund = next((item for item in refund_records if item.get("refund_id") == refund_id), None)
            if not known_refund or int(known_refund.get("amount", 0)) != refund_amount:
                refund_row.status = "review_required"
                refund_row.payload = {
                    **refund_row.payload,
                    "payment_status": "refund_mismatch",
                    "last_refund_status": "mismatch",
                    "last_refund_id": refund_id,
                }
            else:
                processed_ids = list(refund_row.payload.get("processed_refund_ids", []))
                if refund_id not in processed_ids:
                    refunded = int(refund_row.payload.get("refunded_amount", 0)) + refund_amount
                    total = int(refund_row.payload.get("amount", 0))
                    refund_status = "refunded" if refunded >= total else "partially_refunded"
                    refund_records = [
                        {**item, "status": "processed"} if item.get("refund_id") == refund_id else item
                        for item in refund_records
                    ]
                    refund_row.payload = {
                        **refund_row.payload,
                        "refunds": refund_records,
                        "refunded_amount": refunded,
                        "processed_refund_ids": [*processed_ids, refund_id],
                        "payment_status": refund_status,
                        "last_refund_status": "processed",
                    }
                    refund_row.status = refund_status
                    if refund_row.owner_id:
                        legacy_ledger = db.scalar(select(BusinessLedgerEntry).where(
                            BusinessLedgerEntry.owner_id == refund_row.owner_id,
                            BusinessLedgerEntry.source == "razorpay_refund",
                            BusinessLedgerEntry.external_ref == refund_id,
                        ))
                        if not legacy_ledger:
                            db.add(BusinessLedgerEntry(
                                owner_id=refund_row.owner_id,
                                entry_type="refund",
                                amount_minor=refund_amount,
                                currency="INR",
                                category="refund",
                                description="Refund " + str(refund_id),
                                source="razorpay_refund",
                                external_ref=refund_id,
                                occurred_at=datetime.now(timezone.utc),
                            ))

        if refund_row.owner_id and refund_request is not None and refund_request.status == "processed":
            ledger = db.scalar(select(BusinessLedgerEntry).where(
                BusinessLedgerEntry.owner_id == refund_row.owner_id,
                BusinessLedgerEntry.source == "razorpay_refund",
                BusinessLedgerEntry.external_ref == refund_id,
            ))
            if not ledger:
                db.add(BusinessLedgerEntry(
                    owner_id=refund_row.owner_id,
                    entry_type="refund",
                    amount_minor=refund_amount,
                    currency="INR",
                    category="refund",
                    description="Refund " + str(refund_id),
                    source="razorpay_refund",
                    external_ref=refund_id,
                    occurred_at=datetime.now(timezone.utc),
                ))

    elif refund_row and event_type == "refund.failed" and refund_id:
        already_processed = (
            (refund_request is not None and refund_request.status == "processed")
            or refund_id in refund_row.payload.get("processed_refund_ids", [])
        )
        if not already_processed:
            if refund_request is not None:
                refund_request.provider_refund_id = refund_request.provider_refund_id or refund_id
                refund_request.provider_status = "failed"
                refund_request.status = "failed"
            refund_records = list(refund_row.payload.get("refunds", []))
            found = False
            for index, item in enumerate(refund_records):
                if item.get("refund_id") == refund_id or (
                    refund_request is not None and item.get("idempotency_key") == refund_request.idempotency_key
                ):
                    refund_records[index] = {**item, "refund_id": refund_id, "status": "failed"}
                    found = True
                    break
            if not found:
                refund_records.append({
                    "refund_id": refund_id,
                    "idempotency_key": refund_request.idempotency_key if refund_request else None,
                    "amount": int(refund_entity.get("amount", 0) or 0),
                    "status": "failed",
                })
            refund_row.payload = {
                **refund_row.payload,
                "refunds": refund_records,
                "last_refund_status": "failed",
                "last_refund_id": refund_id,
            }

    db.add(PaymentWebhookEvent(
        event_id=event_id,
        event_type=event_type,
        order_id=order_id,
        payment_id=payment_id or refund_payment_id,
    ))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return {"accepted": True, "idempotent": True, "event_id": event_id}
    return {
        "accepted": True,
        "idempotent": False,
        "matched_order": bool(payment_row),
        "matched_subscription": bool(subscription_row),
        "matched_refund_payment": bool(refund_row),
        "amount_matches": amount_matches,
        "event": event_type,
    }

@app.post("/api/v1/engineering/run-python")
def engineering_run_python(body:SandboxRunRequest, _=Depends(require_local_access)):
    try:
        return run_python([item.model_dump() for item in body.files], body.entrypoint, body.stdin, body.timeout_seconds)
    except SandboxUnavailable as exc:
        raise HTTPException(503, str(exc))
    except SandboxInputError as exc:
        raise HTTPException(422, str(exc))

@app.get("/api/v1/engineering/challenges")
def engineering_challenges(_=Depends(require_local_access)):
    from app.challenges import public_challenges
    return public_challenges()

@app.post("/api/v1/engineering/challenges/{challenge_id}/assess")
def engineering_assess_challenge(challenge_id:str,body:ChallengeAssessmentRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    from app.challenges import PYTHON_CHALLENGES
    challenge=PYTHON_CHALLENGES.get(challenge_id)
    if not challenge: raise HTTPException(404,"Coding challenge not found.")
    results=[]
    for index,test_case in enumerate(challenge["tests"],start=1):
        try:
            run=run_python([item.model_dump() for item in body.files],body.entrypoint,test_case["stdin"],timeout=5)
        except SandboxUnavailable as exc:
            raise HTTPException(503,str(exc))
        except SandboxInputError as exc:
            raise HTTPException(422,str(exc))
        actual=run.get("stdout","").strip()
        expected=test_case["expected"].strip()
        passed=run.get("status")=="passed" and actual==expected
        results.append({"case":index,"label":test_case["label"],"passed":passed,"runner_status":run.get("status"),
            "actual_output":actual,"stderr":run.get("stderr","")[:2000],"timed_out":run.get("timed_out",False)})
    passed_count=sum(1 for result in results if result["passed"])
    score=round(passed_count/len(results)*100)
    result={"challenge_id":challenge_id,"title":challenge["title"],"status":"passed" if passed_count==len(results) else "needs_revision",
        "score":score,"passed_cases":passed_count,"total_cases":len(results),"results":results,
        "assessment_mode":"docker-isolated-hidden-test-suite","limitation":"This score reflects only the listed challenge test suite; it is not a full code-quality, security or correctness proof."}
    db.add(Resource(resource_type="assessment",title=f"Python challenge: {challenge['title']}",status="completed" if score==100 else "needs_revision",payload=result))
    db.commit()
    return result

@app.post("/api/v1/academy/tutor/feedback")
def academy_tutor_feedback(body:TutorFeedbackRequest, db:Session=Depends(get_db), _=Depends(require_local_access)):
    try:
        node = academy_get_node(db, body.skill_id)
        if not node.payload.get("unlocked"):
            raise HTTPException(409, "This skill is still locked.")
        from app.llm import model_is_configured, ModelProviderError
        if model_is_configured():
            try:
                result = model_tutor_feedback({"id":node.id,"title":node.title,"objective":node.payload.get("objective"),
                    "stage_guidance":node.payload.get("stage_content",{}).get(body.stage)}, body.stage, body.response)
            except ModelProviderError as exc:
                raise HTTPException(502, str(exc))
        else:
            result = adaptive_tutor_feedback({"id": node.id}, body.stage, body.response)
        return result
    except ValueError as exc:
        raise HTTPException(400, str(exc))

@app.get("/api/v1/implementation")
def implementation(_=Depends(require_local_access)):
    """Return the current 22-phase capability map, including honest runtime boundaries."""
    rows = [
      (1, "Foundation", "implemented", "React/TypeScript/Vite, FastAPI, SQLAlchemy, Alembic, SQLite local mode and PostgreSQL production support."),
      (2, "Personal AI Kernel", "bounded", "Persistent conversations and explicit memory lifecycle; deterministic local responses with optional model-assisted chat and retrieval."),
      (3, "Companion & Voice", "runtime-gated", "Three.js GLB viewer and procedural fallback, browser speech, speech interruption and viseme hooks; authored Blender asset and external voice runtimes require target-machine QA."),
      (4, "Agent Registry & Autonomous Execution", "bounded", "Role-scoped tools, approval-first plans, sequential checkpoints, retries and audit records; distributed durable workers and unrestricted autonomous side effects are not claimed."),
      (5, "Dynamic Workspaces", "implemented", "Persistent workspaces, linked tasks, priority/status transitions and responsive task board; generated layouts and advanced workspace automation remain future work."),
      (6, "Learning & Academy", "bounded", "Persistent course/lesson repository, eleven learning paths, ordered skill progression, linked assessments, Knowledge Library, retrieval and quizzes; scanned-PDF OCR and validated semantic grading are not implemented."),
      (7, "Daily Feed & Technology Intelligence", "bounded", "Finite category-balanced feed and allowlisted official RSS sources with bounded parsing, canonical URL deduplication, publication-recency ranking and freshness labels; independent fact verification is not claimed."),
      (8, "Engineering Lab", "runtime-gated", "Docker-gated isolated code execution and hidden-test assessment; CI exercises live Python/C/JavaScript containers, while target-machine resource-enforcement and worker-isolation QA remain release gates."),
      (9, "Creator & Content Production", "credential-gated", "Editable/versioned drafts, review-first state transitions, GitHub publishing and credential-gated LinkedIn text, YouTube video and Instagram image publishing."),
      (10, "Platform Integrations", "credential-gated", "GitHub, Google, LinkedIn and Meta OAuth with signed one-time state and encrypted tokens; local disconnect controls are implemented; remote grant revocation, provider app approvals and live provider testing remain external."),
      (11, "Monetization & Business Intelligence", "credential-gated", "Owner-scoped ledger, invoice lifecycle, currency-safe summaries, Razorpay orders/subscriptions/refunds, signed webhook reconciliation and subscription usage quotas."),
      (12, "Analytics & Personal Growth", "bounded", "Consent-aware 7–365 day evidence analytics, skill/goal/focus summaries and trends; predictive validity requires real longitudinal evaluation."),
      (13, "Proactive Intelligence", "bounded", "Persistent tenant-scoped in-app notifications, reminders, due-goal nudges, read/snooze and scheduler processing; external push/email/SMS delivery is not implemented."),
      (14, "Security, Reliability & Quality", "implemented", "Principal-scoped API access, route-boundary tests, database-backed production rate limiting, audit metadata, token revocation/rotation, security headers and readiness checks; independent penetration testing remains external."),
      (15, "Character Studio & Animation", "runtime-gated", "Character profiles/versioning, reference conditioning, editable timelines, speech, render jobs, GLB/MP4/SRT/WAV export and optional forced alignment; Blender/FFmpeg/TTS/MFA runtime and visual QA are external gates."),
      (16, "Engineering Arena", "runtime-gated", "Ten engineering tracks, DSA progression, C/Python/JavaScript/SQL practice, hidden tests, Docker-isolated runners, interviews, mentor, patterns and achievements; real container/browser QA remains a release gate."),
      (17, "Mission Control, Project Forge & Proof of Skill", "bounded", "Missions, incident investigations, project plans/artifacts, sandbox execution, evidence aggregation, career gap analysis, portfolio export and explicit GitHub publishing; open-ended project review remains human-led."),
      (18, "Learning-to-Proof Assessment Bridge", "implemented", "Linked Academy Practice stages require accepted Engineering Arena hidden-test evidence before project submission."),
      (19, "Production Security Hardening", "implemented", "Fail-closed production configuration, HTTPS/trusted hosts, streamed request limits, PostgreSQL TLS, database-backed shared rate limits, encrypted OAuth credentials and operational backup/restore scripts."),
      (20, "Engineering Curriculum Expansion", "implemented", "Ten engineering tracks, eleven Academy paths and curated linked challenge/prerequisite coverage."),
      (21, "Interactive Engineering Workspaces", "bounded", "Monaco workspaces, algorithm visualization, isolated browser previews, local ML lab, RAG evaluator, architecture canvas and multi-file project tools; real-browser isolation/accessibility QA remains."),
      (22, "Adaptive Skill Intelligence & Retention", "experimental", "Daily OS evidence instrumentation, learner state, explainable recommendations, adaptive scheduling, retention refreshers and consent-gated per-principal assessment baseline; predictive quality remains experimental pending longitudinal evaluation."),
    ]
    return [{"phase": number, "name": name, "status": status, "note": note}
            for number, name, status, note in rows]
