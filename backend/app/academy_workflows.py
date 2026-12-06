"""Mission Control, Project Forge, Proof of Skill and local collaboration workflows."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Literal
import re
import json
import uuid
import hashlib
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.security import require_local_access
from app.daily_os_intelligence import emit_activity_event
from app.sandbox import run_python, run_c, run_javascript, SandboxUnavailable, SandboxInputError
from app.integrations import publish_github_file

router = APIRouter(prefix="/api/v4/academy", tags=["Academy Workflows"])

def now(): return datetime.now(timezone.utc).isoformat()
def validate_url(value: str | None, *, allow_local: bool = False) -> None:
    if value is None: return
    parsed=urlparse(value)
    if parsed.scheme=="https" and parsed.netloc: return
    if allow_local and parsed.scheme=="http" and parsed.hostname in {"localhost","127.0.0.1"}: return
    raise HTTPException(422,"URL must use HTTPS (HTTP is allowed only for localhost development URLs)")
def rows(db: Session, kind: str): return db.scalars(select(Resource).where(Resource.resource_type==kind).order_by(Resource.updated_at.desc())).all()
def get_row(db: Session, kind: str, row_id: int):
    row=db.get(Resource,row_id)
    if not row or row.resource_type!=kind: raise ValueError("Record not found")
    return row

def view(row: Resource):
    payload=dict(row.payload)
    if row.resource_type=="academy_project":
        payload["artifacts"]=[{k:v for k,v in item.items() if k!="content"} | {"content_length":len(item.get("content", ""))} for item in payload.get("artifacts",[])]
        payload["executions"]=[{**item,"stdout":str(item.get("stdout", ""))[:2000],"stderr":str(item.get("stderr", ""))[:2000]} for item in payload.get("executions",[])[-10:]]
        if payload.get("last_execution"):
            last=payload["last_execution"];payload["last_execution"]={**last,"stdout":str(last.get("stdout", ""))[:2000],"stderr":str(last.get("stderr", ""))[:2000]}
    return {"id":row.id,"title":row.title,"status":row.status,**payload,"created_at":row.created_at.isoformat() if row.created_at else None,"updated_at":row.updated_at.isoformat() if row.updated_at else None}

def validate_project_path(path: str) -> str:
    value=path.replace("\\", "/").strip()
    parts=value.split("/")
    if value.startswith("/") or any(part in {"", ".", ".."} for part in parts) or not re.fullmatch(r"[A-Za-z0-9._/-]+",value):
        raise HTTPException(422,"Artifact path must be a safe relative project path")
    blocked={"id_rsa","id_ed25519","credentials.json","secrets.json",".npmrc",".pypirc"}
    filename=parts[-1].lower()
    if any(part.lower() in {".git","node_modules",".venv","__pycache__",".ssh",".aws"} for part in parts) or filename.startswith(".env") or filename in blocked or filename.endswith((".pem",".key",".p12",".pfx")):
        raise HTTPException(422,"Credential, key and dependency paths cannot be stored as project artifacts")
    return value

def validate_artifact_content(content: str) -> None:
    patterns=[r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",r"gh[pousr]_[A-Za-z0-9]{20,}",r"AKIA[0-9A-Z]{16}",r"sk-[A-Za-z0-9_-]{20,}",r"xox[baprs]-[A-Za-z0-9-]{20,}",r"(?i)(?:api[_-]?key|client[_-]?secret|access[_-]?token|refresh[_-]?token|password)\s*[:=]\s*['\"][^'\"]{12,}['\"]"]
    if any(re.search(pattern,content) for pattern in patterns): raise HTTPException(422,"Artifact appears to contain a credential or private key")

class MissionCreate(BaseModel):
    title: str = Field(min_length=3,max_length=180)
    problem_statement: str = Field(min_length=20,max_length=8000)
    deliverables: list[str] = Field(min_length=1,max_length=30)
    required_skills: list[str] = Field(default_factory=list,max_length=30)
    recommended_technologies: list[str] = Field(default_factory=list,max_length=30)
    technical_constraints: list[str] = Field(default_factory=list,max_length=30)
    tasks: list[str] = Field(default_factory=list,max_length=50)
    mission_type: Literal["standard","reverse_engineering","incident","boss"] = "standard"

class MissionPatch(BaseModel):
    status: Literal["planned","in_progress","submitted","completed"] | None = None
    notes: str | None = Field(default=None,max_length=12000)
    repository_url: str | None = Field(default=None,max_length=2048)
    evidence: list[str] | None = Field(default=None,max_length=30)
    completed_tasks: list[int] | None = Field(default=None,max_length=50)
    review_score: int | None = Field(default=None,ge=0,le=100)
    review_notes: str | None = Field(default=None,max_length=8000)

class ProjectCreate(BaseModel):
    title: str = Field(min_length=3,max_length=180)
    objective: str = Field(min_length=20,max_length=8000)
    requirements: list[str] = Field(min_length=1,max_length=50)
    tech_stack: list[str] = Field(default_factory=list,max_length=30)
    milestones: list[str] = Field(default_factory=list,max_length=50)
    repository_url: str | None = Field(default=None,max_length=2048)

class ProjectPatch(BaseModel):
    status: Literal["planning","building","testing","deployed"] | None = None
    repository_url: str | None = Field(default=None,max_length=2048)
    deployment_url: str | None = Field(default=None,max_length=2048)
    notes: str | None = Field(default=None,max_length=12000)
    completed_milestones: list[int] | None = Field(default=None,max_length=50)
    test_summary: str | None = Field(default=None,max_length=8000)

class ProjectArtifactCreate(BaseModel):
    path: str = Field(min_length=1,max_length=240)
    kind: Literal["specification","architecture","source","test","readme","configuration","other"] = "source"
    language: str = Field(default="text",max_length=40)
    content: str = Field(min_length=1,max_length=100000)

class ProjectArtifactPatch(BaseModel):
    kind: Literal["specification","architecture","source","test","readme","configuration","other"] | None = None
    language: str | None = Field(default=None,max_length=40)
    content: str | None = Field(default=None,min_length=1,max_length=100000)

class ProjectRunFile(BaseModel):
    name: str = Field(min_length=1,max_length=128)
    content: str = Field(max_length=64000)

class ProjectRunRequest(BaseModel):
    language: Literal["python","c","javascript"]
    files: list[ProjectRunFile] = Field(min_length=1,max_length=12)
    entrypoint: str = Field(min_length=1,max_length=128)
    stdin: str = Field(default="",max_length=12000)
    timeout_seconds: int = Field(default=5,ge=1,le=8)

class ProjectPublishRequest(BaseModel):
    owner: str = Field(min_length=1,max_length=100,pattern=r"^[A-Za-z0-9-]+$")
    repository: str = Field(min_length=1,max_length=100,pattern=r"^[A-Za-z0-9_.-]+$")
    confirm_publish: bool = False

class IntentPlan(BaseModel):
    intent: str = Field(min_length=10,max_length=4000)

class TeamCreate(BaseModel):
    title: str = Field(min_length=3,max_length=180)
    objective: str = Field(min_length=20,max_length=4000)
    roles: list[Literal["frontend_engineer","backend_engineer","database_engineer","qa_engineer","technical_lead"]] = Field(min_length=2,max_length=5)
    tasks: list[str] = Field(default_factory=list,max_length=30)

class CareerProfileRequest(BaseModel):
    target_role: str = Field(min_length=2,max_length=120)
    self_reported_skills: list[str] = Field(default_factory=list,max_length=100)
    summary: str = Field(default="",max_length=4000)

class CareerCompareRequest(BaseModel):
    role_title: str = Field(min_length=2,max_length=120)
    required_skills: list[str] = Field(min_length=1,max_length=100)

MISSION_TEMPLATES = [
 {"id":"rest-auth-api","title":"Build an authenticated REST API","mission_type":"standard","required_skills":["Python","FastAPI","HTTP","SQL","Authentication","Testing"],"deliverables":["API contract","Database schema","Working endpoints","Automated tests","README and setup guide"],"tasks":["Understand requirements","Design API and data model","Implement endpoints","Add authentication and validation","Write tests","Document and submit"]},
 {"id":"reverse-debug-api","title":"Reverse engineer a broken API","mission_type":"reverse_engineering","required_skills":["Debugging","HTTP","Logging","Testing"],"deliverables":["Reproduction steps","Root cause analysis","Patch","Regression tests","Incident report"],"tasks":["Reproduce the defect","Inspect logs and traces","Identify root cause","Implement fix","Add regression tests","Write incident report"]},
 {"id":"production-latency","title":"Production API latency incident","mission_type":"incident","required_skills":["Profiling","Databases","Caching","Observability"],"deliverables":["Incident timeline","Root cause","Mitigation","Permanent fix","Postmortem"],"tasks":["Establish baseline","Inspect query and request traces","Identify bottleneck","Mitigate impact","Validate improvement","Write postmortem"]},
 {"id":"capstone-saas","title":"Build a full-stack project platform","mission_type":"boss","required_skills":["Frontend","Backend","Database","API","Testing","Deployment"],"deliverables":["Requirements","Architecture","Database","Application","Tests","Deployment","Technical walkthrough"],"tasks":["Requirements discovery","Architecture and schema","Frontend implementation","Backend implementation","Integration and testing","Deployment and documentation"]},
]

@router.get("/mission-templates")
def mission_templates(_=Depends(require_local_access)): return MISSION_TEMPLATES

@router.get("/missions")
def mission_list(db:Session=Depends(get_db),_=Depends(require_local_access)): return [view(r) for r in rows(db,"academy_mission")]

@router.post("/missions")
def mission_create(body:MissionCreate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    tasks=[{"title":t,"completed":False} for t in body.tasks]
    payload={**body.model_dump(exclude={"title"}),"tasks":tasks,"status":"planned","created_at":now(),"updated_at":now(),"review":None}
    row=Resource(resource_type="academy_mission",title=body.title,status="planned",payload=payload);db.add(row);db.commit();db.refresh(row);return view(row)

@router.patch("/missions/{mission_id}")
def mission_update(mission_id:int,body:MissionPatch,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_mission",mission_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    data=body.model_dump(exclude_unset=True); new_status=data.pop("status",None)
    validate_url(data.get("repository_url"))
    if "completed_tasks" in data:
        indexes=set(data.pop("completed_tasks") or [])
        tasks=list(row.payload.get("tasks",[]))
        if any(i<0 or i>=len(tasks) for i in indexes): raise HTTPException(422,"Completed task index is invalid")
        for i,task in enumerate(tasks): task["completed"]=i in indexes or task.get("completed",False)
        row.payload={**row.payload,"tasks":tasks}
    if new_status:
        transitions={"planned":{"in_progress"},"in_progress":{"planned","submitted"},"submitted":{"in_progress","completed"},"completed":set()}
        if new_status not in transitions.get(row.status,set()): raise HTTPException(409,f"Invalid mission transition: {row.status} → {new_status}")
        if new_status=="submitted":
            if row.payload.get("tasks") and not all(t.get("completed") for t in row.payload["tasks"]): raise HTTPException(409,"Complete every mission task before submission")
            if not (data.get("repository_url") or row.payload.get("repository_url") or data.get("evidence") or row.payload.get("evidence")): raise HTTPException(409,"Attach a repository URL or evidence before submission")
        if new_status=="completed":
            score=data.get("review_score",row.payload.get("review_score"))
            notes=data.get("review_notes",row.payload.get("review_notes"))
            if score is None or score<80 or not notes: raise HTTPException(409,"Completion requires a review score of at least 80 and reviewer notes")
    row.payload={**row.payload,**data,"status":new_status or row.status,"updated_at":now()}
    if new_status: row.status=new_status
    if new_status=="completed":
        row.payload["review"]={"score":row.payload.get("review_score"),"notes":row.payload.get("review_notes"),"reviewed_at":now()}
        db.add(Resource(resource_type="evidence_item",title=f"Mission: {row.title}",status="reviewed",payload={"evidence_type":"engineering_mission","reference_id":row.id,"skills":row.payload.get("required_skills",[]),"repository_url":row.payload.get("repository_url"),"review_score":row.payload.get("review_score"),"verified_at":now()}))
    db.commit();db.refresh(row);return view(row)

@router.get("/projects")
def project_list(db:Session=Depends(get_db),_=Depends(require_local_access)): return [view(r) for r in rows(db,"academy_project")]

@router.post("/projects")
def project_create(body:ProjectCreate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    validate_url(body.repository_url)
    payload={**body.model_dump(exclude={"title"}),"milestones":body.milestones or ["Core implementation","Automated tests","Documentation and deployment"],"status":"planning","completed_milestones":[],"created_at":now(),"updated_at":now()}
    row=Resource(resource_type="academy_project",title=body.title,status="planning",payload=payload);db.add(row);db.commit();db.refresh(row);return view(row)

@router.post("/projects/plan")
def project_plan(body:IntentPlan,db:Session=Depends(get_db),_=Depends(require_local_access)):
    intent=body.intent; text=intent.lower()
    technology_map={"frontend":["HTML","CSS","JavaScript","React"],"backend":["Python","FastAPI","REST APIs","SQL"],"database":["SQL","Normalization","Indexing"],"ai":["Python","Data Processing","Model Evaluation"],"rag":["RAG","Embeddings","Vector Search","Retrieval Evaluation"],"agent":["Tool Calling","Permissions","Planning","Memory"],"docker":["Docker","CI/CD","Deployment"]}
    stack=[]
    for key,values in technology_map.items():
        if key in text: stack.extend(values)
    if not stack: stack=["Requirements Engineering","Frontend","Backend","Database","Testing","Deployment"]
    milestones=["Requirements and acceptance criteria","Architecture and data model","Core implementation","Integration and testing","Documentation and deployment"]
    requirements_list=["Define functional requirements","Define non-functional requirements","Document acceptance criteria"]
    skills=[]
    for term in ["Python","FastAPI","React","SQL","Docker","DSA","LLM","RAG","Agent"]:
        if term.lower() in text: skills.append(term)
    plan_source="deterministic-intent-mapping"
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            generated=complete_json("You are a senior software architect. Turn the user's project intent into an implementable project plan. Return JSON only with title (string), requirements (3-20 concise strings), tech_stack (3-15 strings), milestones (4-12 ordered strings), identified_skills (0-20 strings), risks (0-12 strings), acceptance_criteria (3-15 strings). Do not claim implementation or deployment has occurred. Avoid credentials and paid-service assumptions.",json.dumps({"intent":intent},ensure_ascii=False),max_tokens=1200)
            def clean_list(key,default,maximum):
                value=generated.get(key)
                if not isinstance(value,list): return default
                cleaned=list(dict.fromkeys(str(item).strip()[:240] for item in value if isinstance(item,str) and item.strip()))
                return cleaned[:maximum] if cleaned else default
            generated_title=generated.get("title")
            if isinstance(generated_title,str) and generated_title.strip(): title=generated_title.strip()[:180]
            else: title=f"Project: {intent[:70]}"
            requirements_list=clean_list("requirements",requirements_list,20)
            stack=clean_list("tech_stack",list(dict.fromkeys(stack)),15)
            milestones=clean_list("milestones",milestones,12)
            skills=clean_list("identified_skills",skills,20)
            risks=clean_list("risks",[],12)
            acceptance=clean_list("acceptance_criteria",[],15)
            plan_source="configured-model-assisted"
        else:
            title=f"Project: {intent[:70]}";risks=[];acceptance=[]
    except Exception:
        title=f"Project: {intent[:70]}";risks=[];acceptance=[]
    payload={"title":title,"objective":intent,"requirements":requirements_list,"tech_stack":list(dict.fromkeys(stack)),"milestones":milestones,"status":"planning","completed_milestones":[],"created_at":now(),"updated_at":now(),"generated_plan":True,"plan_source":plan_source,"identified_skills":skills,"risks":risks,"acceptance_criteria":acceptance}
    row=Resource(resource_type="academy_project",title=payload["title"],status="planning",payload=payload);db.add(row);db.commit();db.refresh(row)
    return view(row)

@router.get("/projects/{project_id}/artifacts")
def project_artifacts(project_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    return [{k:v for k,v in artifact.items() if k!="content"} | {"content_length":len(artifact.get("content", ""))} for artifact in row.payload.get("artifacts",[])]

@router.post("/projects/{project_id}/artifacts")
def project_artifact_create(project_id:int,body:ProjectArtifactCreate,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    path=validate_project_path(body.path);validate_artifact_content(body.content)
    artifacts=list(row.payload.get("artifacts",[]))
    if any(item.get("path")==path for item in artifacts): raise HTTPException(409,"An artifact already exists at this path")
    if len(artifacts)>=100 or sum(len(item.get("content", "")) for item in artifacts)+len(body.content)>2_000_000: raise HTTPException(413,"Project artifact storage limit reached (100 files / 2 MB total)")
    item={"id":str(uuid.uuid4()),"path":path,"kind":body.kind,"language":body.language,"content":body.content,"created_at":now(),"updated_at":now()}
    row.payload={**row.payload,"artifacts":artifacts+[item],"updated_at":now()}
    emit_activity_event(
        db, source="project_forge", activity_type="project",
        action="project_artifact_created", outcome="submitted",
        skill_tags=list(dict.fromkeys((row.payload.get("identified_skills") or [])[:20])),
        evidence_ref=f"project:{project_id}:artifact:{item['id']}",
        idempotency_key=f"project:{project_id}:artifact:{item['id']}:created",
        owner_id=principal["user_id"],
    )
    db.commit();db.refresh(row)
    return {k:v for k,v in item.items() if k!="content"} | {"content_length":len(item["content"])}

@router.get("/projects/{project_id}/artifacts/{artifact_id}")
def project_artifact_detail(project_id:int,artifact_id:str,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    item=next((x for x in row.payload.get("artifacts",[]) if x.get("id")==artifact_id),None)
    if not item: raise HTTPException(404,"Project artifact not found")
    return item

@router.patch("/projects/{project_id}/artifacts/{artifact_id}")
def project_artifact_update(project_id:int,artifact_id:str,body:ProjectArtifactPatch,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    artifacts=list(row.payload.get("artifacts",[]));item=next((x for x in artifacts if x.get("id")==artifact_id),None)
    if not item: raise HTTPException(404,"Project artifact not found")
    data=body.model_dump(exclude_unset=True)
    if "content" in data:
        validate_artifact_content(data["content"])
        if sum(len(x.get("content", "")) for x in artifacts)-len(item.get("content", ""))+len(data["content"])>2_000_000: raise HTTPException(413,"Project artifact storage limit reached (2 MB total)")
    item={**item,**data,"updated_at":now()};artifacts=[item if x.get("id")==artifact_id else x for x in artifacts]
    row.payload={**row.payload,"artifacts":artifacts,"updated_at":now()};db.commit();db.refresh(row)
    return {k:v for k,v in item.items() if k!="content"} | {"content_length":len(item.get("content", ""))}

@router.delete("/projects/{project_id}/artifacts/{artifact_id}")
def project_artifact_delete(project_id:int,artifact_id:str,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    artifacts=list(row.payload.get("artifacts",[]));remaining=[x for x in artifacts if x.get("id")!=artifact_id]
    if len(remaining)==len(artifacts): raise HTTPException(404,"Project artifact not found")
    row.payload={**row.payload,"artifacts":remaining,"updated_at":now()};db.commit()
    return {"deleted":True,"artifact_id":artifact_id}

@router.post("/projects/{project_id}/run")
def project_run(project_id:int,body:ProjectRunRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    files=[item.model_dump() for item in body.files]
    names=[item["name"] for item in files]
    if len(set(names))!=len(names) or body.entrypoint not in names: raise HTTPException(422,"Project run files must have unique names and include the entrypoint")
    if any(".." in name.split("/") or name.startswith("/") or "\\" in name for name in names): raise HTTPException(422,"Project run contains an unsafe path")
    runner={"python":run_python,"c":run_c,"javascript":run_javascript}[body.language]
    try: result=runner(files,body.entrypoint,body.stdin,body.timeout_seconds)
    except SandboxUnavailable as exc: raise HTTPException(503,str(exc))
    except SandboxInputError as exc: raise HTTPException(422,str(exc))
    execution={"id":str(uuid.uuid4()),"language":body.language,"entrypoint":body.entrypoint,"status":result.get("status"),"exit_code":result.get("exit_code"),"stdout":str(result.get("stdout", ""))[:12000],"stderr":str(result.get("stderr", ""))[:12000],"execution_ms":result.get("execution_ms"),"isolation":result.get("isolation"),"source_files":[{"path":item["name"],"sha256":hashlib.sha256(item["content"].encode("utf-8")).hexdigest(),"bytes":len(item["content"].encode("utf-8"))} for item in files],"created_at":now()}
    history=list(row.payload.get("executions",[]));history.append(execution)
    row.payload={**row.payload,"executions":history[-30:],"last_execution":execution,"updated_at":now()};db.commit()
    return execution

@router.post("/projects/{project_id}/publish")
def project_publish(project_id:int,body:ProjectPublishRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if not body.confirm_publish: raise HTTPException(409,"Explicit confirmation is required before publishing project artifacts")
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    artifacts=row.payload.get("artifacts",[])
    if len(artifacts)>20: raise HTTPException(413,"At most 20 project artifacts can be published in one operation")
    manifest=[f"# {row.title}","",row.payload.get("objective", ""),"","## Requirements"]
    manifest.extend(f"- {item}" for item in row.payload.get("requirements",[]))
    manifest.extend(["","## Technology stack",", ".join(row.payload.get("tech_stack",[])),"","## Milestones"])
    manifest.extend(f"- [{'x' if i in row.payload.get('completed_milestones',[]) else ' '}] {item}" for i,item in enumerate(row.payload.get("milestones",[])))
    files=[(".companion/PROJECT.md","\n".join(manifest))]+[(item["path"],item["content"]) for item in artifacts]
    published=[]
    try:
        for path,content in files:
            validate_project_path(path)
            published.append({"path":path,**publish_github_file(db,body.owner,body.repository,path,content,commit_message=f"Companion Academy project sync: {row.title[:100]}")})
    except HTTPException as exc:
        history=list(row.payload.get("github_publish_history",[]));history.append({"owner":body.owner,"repository":body.repository,"published_at":now(),"status":"partial" if published else "failed","files":published,"error":str(exc.detail)[:1000]})
        row.payload={**row.payload,"github_publish_history":history[-20:],"updated_at":now()};db.commit()
        raise HTTPException(502,f"GitHub sync stopped after {len(published)} file(s); inspect the saved partial sync record. {exc.detail}")
    history=list(row.payload.get("github_publish_history",[]));history.append({"owner":body.owner,"repository":body.repository,"published_at":now(),"status":"completed","files":published})
    row.payload={**row.payload,"github_publish_history":history[-20:],"updated_at":now()};db.commit()
    return {"published":True,"owner":body.owner,"repository":body.repository,"files":published}

@router.patch("/projects/{project_id}")
def project_update(project_id:int,body:ProjectPatch,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: row=get_row(db,"academy_project",project_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    data=body.model_dump(exclude_unset=True); new_status=data.pop("status",None)
    validate_url(data.get("repository_url")); validate_url(data.get("deployment_url"),allow_local=True)
    if "completed_milestones" in data:
        indexes=set(data["completed_milestones"] or [])
        milestones=row.payload.get("milestones",[])
        if any(i<0 or i>=len(milestones) for i in indexes): raise HTTPException(422,"Completed milestone index is invalid")
    if new_status:
        transitions={"planning":{"building"},"building":{"testing"},"testing":{"building","deployed"},"deployed":set()}
        if new_status not in transitions.get(row.status,set()): raise HTTPException(409,f"Invalid project transition: {row.status} → {new_status}")
        milestones_done=data.get("completed_milestones",row.payload.get("completed_milestones",[]))
        if new_status=="testing" and len(milestones_done)<max(1,len(row.payload.get("milestones",[]))-1): raise HTTPException(409,"Complete implementation milestones before testing")
        if new_status=="deployed" and not (data.get("deployment_url") or row.payload.get("deployment_url")): raise HTTPException(409,"A deployment URL is required before marking a project deployed")
    row.payload={**row.payload,**data,"status":new_status or row.status,"updated_at":now()}
    if new_status: row.status=new_status
    if new_status=="deployed":
        db.add(Resource(resource_type="evidence_item",title=f"Project: {row.title}",status="self_reported",payload={"evidence_type":"deployed_project","reference_id":row.id,"skills":row.payload.get("tech_stack",[]),"repository_url":row.payload.get("repository_url"),"deployment_url":row.payload.get("deployment_url"),"verified_at":now()}))
    db.commit();db.refresh(row);return view(row)

@router.get("/evidence")
def proof_of_skill(db:Session=Depends(get_db),_=Depends(require_local_access)):
    evidence=[view(r) for r in rows(db,"evidence_item")]
    for r in rows(db,"engineering_reward"):
        evidence.append({"id":f"arena-{r.id}","title":f"Accepted challenge: {r.payload.get('problem_id')}","status":"test_verified","evidence_type":"coding_challenge","skills":[r.payload.get("track_id")],"xp":r.payload.get("xp"),"verified_at":r.payload.get("awarded_at")})
    for r in rows(db,"skill"):
        if r.status=="completed": evidence.append({"id":f"academy-{r.id}","title":r.title,"status":"completed","evidence_type":"academy_skill","skills":[r.payload.get("domain", "Learning")],"verified_at":r.updated_at.isoformat() if r.updated_at else None})
    return sorted(evidence,key=lambda item:item.get("verified_at") or "",reverse=True)

@router.get("/portfolio")
def portfolio(db:Session=Depends(get_db),_=Depends(require_local_access)):
    evidence=proof_of_skill(db)
    skills=sorted({skill for item in evidence for skill in item.get("skills",[]) if skill})
    return {"profile_title":"Companion Academy · Proof of Skill","verified_skills":skills,"evidence_count":len(evidence),"evidence":evidence,"markdown":"# Proof of Skill\\n\\n"+"\\n".join(f"- {item['title']} — {item['status']}" for item in evidence)}

@router.get("/teams")
def team_list(db:Session=Depends(get_db),_=Depends(require_local_access)): return [view(r) for r in rows(db,"academy_team")]

@router.post("/teams")
def team_create(body:TeamCreate,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if len(set(body.roles))!=len(body.roles): raise HTTPException(422,"Team roles must be unique")
    payload={"objective":body.objective,"roles":[{"role":role,"assigned_to":"local-simulation","status":"unassigned"} for role in body.roles],"tasks":[{"title":task,"status":"open"} for task in body.tasks],"mode":"single-user-collaboration-simulation","created_at":now()}
    row=Resource(resource_type="academy_team",title=body.title,status="planning",payload=payload);db.add(row);db.commit();db.refresh(row);return view(row)


@router.get("/career/profile")
def career_profile(db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.scalar(select(Resource).where(Resource.resource_type=="career_profile").order_by(Resource.updated_at.desc()))
    return view(row) if row else {"target_role":"","self_reported_skills":[],"summary":""}

@router.post("/career/profile")
def career_profile_save(body:CareerProfileRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    row=db.scalar(select(Resource).where(Resource.resource_type=="career_profile").order_by(Resource.updated_at.desc()))
    payload={**body.model_dump(),"updated_at":now()}
    if row: row.payload=payload;row.title=body.target_role
    else: row=Resource(resource_type="career_profile",title=body.target_role,payload=payload);db.add(row)
    db.commit();db.refresh(row);return view(row)

@router.post("/career/compare")
def career_compare(body:CareerCompareRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    evidence=proof_of_skill(db)
    verified=set(); self_reported=set()
    for item in evidence:
        for skill in item.get("skills",[]):
            if item.get("status") in {"reviewed","test_verified","completed"}: verified.add(str(skill).lower())
            else: self_reported.add(str(skill).lower())
    profile_row=db.scalar(select(Resource).where(Resource.resource_type=="career_profile").order_by(Resource.updated_at.desc()))
    if profile_row: self_reported.update(str(skill).lower() for skill in profile_row.payload.get("self_reported_skills",[]))
    results=[]
    for skill in body.required_skills:
        key=skill.lower()
        status="verified" if key in verified else "self-reported" if key in self_reported else "needs-evidence"
        results.append({"skill":skill,"status":status})
    ready=sum(1 for item in results if item["status"]=="verified")
    return {"role_title":body.role_title,"required_skills":results,"verified_count":ready,"total":len(results),"readiness_percent":round(ready/max(1,len(results))*100),"recommended_action":"Build evidence for the missing skills before presenting them as verified." if ready<len(results) else "Prepare project walkthroughs and interview explanations for each verified skill."}

@router.get("/career/resume-evidence.md")
def career_resume_evidence(db:Session=Depends(get_db),_=Depends(require_local_access)):
    from fastapi.responses import PlainTextResponse
    evidence=proof_of_skill(db)
    verified=[item for item in evidence if item.get("status") in {"reviewed","test_verified","completed"}]
    lines=["# Career Evidence Summary","","This document lists recorded learning and project evidence. It is not a certification.","","## Demonstrated work"]
    lines.extend(f"- **{item['title']}** — {item.get('status')} · {', '.join(item.get('skills',[]))}" for item in verified)
    lines.extend(["","## Additional self-reported work"])
    lines.extend(f"- {item['title']}" for item in evidence if item.get("status")=="self_reported")
    return PlainTextResponse("\n".join(lines),media_type="text/markdown")
