"""Scenario-based engineering incident investigation and evidence capture."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.security import require_local_access

router = APIRouter(prefix="/api/v1/engineering-arena/incidents", tags=["Engineering Incident Mode"])

def now() -> str: return datetime.now(timezone.utc).isoformat()

INCIDENTS: dict[str, dict[str, Any]] = {
 "api-latency-001": {"id":"api-latency-001","title":"API latency regression after deployment","severity":"SEV-2","system":"Commerce API","scenario":"P95 latency increased from 150 ms to 4.2 s shortly after a release. Error rate is stable, but database connection wait time and request queue depth are rising.","symptoms":["P95 latency: 150 ms → 4.2 s","HTTP 5xx rate remains near baseline","DB connection wait: 20 ms → 2.8 s","Request queue depth is increasing"],"timeline":["09:00 — release 2026.12.05.3 deployed","09:07 — P95 latency alert fires","09:10 — database connection wait begins rising","09:14 — autoscaling adds two API instances"],"evidence":[{"id":"api-logs","title":"Application log sample","kind":"logs","content":"09:06:41 GET /orders 200 duration_ms=4120 db_pool_wait_ms=2790\n09:06:42 GET /orders 200 duration_ms=3980 db_pool_wait_ms=2710\n09:06:43 GET /health 200 duration_ms=4\n09:06:44 GET /orders 200 duration_ms=4210 db_pool_wait_ms=2840"},{"id":"api-db-metrics","title":"Database pool metrics","kind":"metrics","content":"Pool size=20; checked_out=20; overflow=0; waiters=64; average query time=18 ms; lock wait=2 ms."},{"id":"api-release-diff","title":"Recent release notes","kind":"change","content":"Added a per-order item enrichment step. The handler now calls the customer profile service once per order item. No batch endpoint was added."}],"tasks":["Establish the blast radius and user impact","Correlate latency with release and dependency metrics","Identify a falsifiable root-cause hypothesis","Propose a reversible mitigation","Define validation and rollback criteria","Write an incident postmortem"],"hints":["Separate database query time from connection-pool wait time.","Compare request fan-out before and after the release.","A mitigation should reduce pressure without hiding the underlying cause."]},
 "memory-leak-002": {"id":"memory-leak-002","title":"Worker memory growth and restart loop","severity":"SEV-2","system":"Background job workers","scenario":"Worker RSS grows steadily from 300 MB to 1.8 GB over six hours. Workers are restarted by the container memory limit and queued jobs begin missing their SLA.","symptoms":["RSS increases after each batch","GC runs more frequently but does not reduce baseline RSS","Queue age exceeds 12 minutes","Restart count increases"],"timeline":["13:00 — worker image deployed","14:30 — memory baseline starts rising","17:00 — first OOM restart","19:00 — queue SLA breached"],"evidence":[{"id":"mem-metrics","title":"Worker memory metrics","kind":"metrics","content":"RSS: 300, 510, 760, 1090, 1430, 1810 MB at hourly intervals. Heap after GC: 180, 390, 650, 970, 1300, 1690 MB."},{"id":"mem-profile","title":"Allocation profile","kind":"profile","content":"Top retained objects: completed_job_context 41%, response_cache 28%, parsed_payload 17%. Cache has no maximum size or TTL."},{"id":"mem-change","title":"Recent code change","kind":"change","content":"Added in-process cache keyed by customer ID. Cache entries store parsed responses and are never invalidated."}],"tasks":["Quantify memory growth rate","Identify retained object ownership","Distinguish leak from expected cache growth","Propose containment and permanent fix","Define soak-test acceptance criteria","Document operational follow-up"],"hints":["Compare live heap and post-GC heap over time.","Inspect object lifetime and cache eviction policy.","Restarting workers is containment, not a permanent fix."]},
 "migration-failure-003": {"id":"migration-failure-003","title":"Database migration blocks production rollout","severity":"SEV-1","system":"Identity database","scenario":"A production migration adds a non-null column to a large users table. The migration holds a lock, blocks writes and causes API requests to time out during rollout.","symptoms":["Migration duration exceeds deployment budget","Write transactions waiting on table lock","API timeout rate rises","Rollback is not immediately safe after partial DDL"],"timeline":["10:00 — migration begins","10:02 — write latency increases","10:04 — lock wait queue grows","10:06 — deployment health check fails"],"evidence":[{"id":"mig-locks","title":"Lock diagnostic","kind":"database","content":"ALTER TABLE users ADD COLUMN risk_tier TEXT NOT NULL DEFAULT 'standard'; active transaction holds ACCESS EXCLUSIVE lock; 84 writers waiting."},{"id":"mig-size","title":"Table size","kind":"metrics","content":"users: 38 million rows, 84 GB. Write throughput baseline 2,400 tx/s."},{"id":"mig-plan","title":"Migration plan","kind":"change","content":"Single-step migration performs DDL and backfill in one transaction. No expand/contract rollout or batched backfill is planned."}],"tasks":["Assess lock impact and deployment safety","Determine database-specific DDL behaviour","Design an expand/contract migration","Plan bounded backfill and validation","Define rollback and forward-fix strategy","Write migration runbook"],"hints":["Separate schema expansion from data backfill.","Consider lock duration, default values and database engine semantics.","A rollback plan must account for writes made after the schema change."]},
 "rag-degradation-004": {"id":"rag-degradation-004","title":"RAG answer quality drops after corpus refresh","severity":"SEV-3","system":"Knowledge assistant","scenario":"Answer citation coverage drops from 92% to 48% after a documentation ingestion refresh. Retrieval latency is unchanged and the model provider has not changed.","symptoms":["Recall@5 falls from 0.88 to 0.43","Citation coverage falls from 92% to 48%","Vector query latency remains stable","Chunk count increases by 4.6×"],"timeline":["08:00 — documentation corpus refresh starts","08:12 — ingestion completes","08:20 — evaluation dashboard detects recall regression","08:30 — support reports uncited answers"],"evidence":[{"id":"rag-eval","title":"Retrieval evaluation sample","kind":"evaluation","content":"Recall@5: 0.43; MRR: 0.31; baseline Recall@5: 0.88; baseline MRR: 0.72."},{"id":"rag-chunks","title":"Chunking configuration diff","kind":"change","content":"Chunk size reduced from 900 to 120 tokens; overlap changed from 120 to 0; headings and parent section metadata are dropped."},{"id":"rag-query","title":"Retrieved passage sample","kind":"retrieval","content":"Top results contain repeated short fragments without document title, heading path or version metadata. Relevant paragraph appears split across four chunks."}],"tasks":["Compare retrieval metrics with baseline","Inspect chunk boundaries and metadata loss","Identify likely retrieval failure modes","Propose a reversible ingestion correction","Define offline evaluation and rollout gates","Write a quality incident report"],"hints":["Check whether chunk boundaries preserve semantic context.","Inspect metadata filters and document-version handling.","Use a fixed evaluation set before changing the production index."]},
 "agent-loop-005": {"id":"agent-loop-005","title":"AI agent enters repeated tool-call loop","severity":"SEV-2","system":"Research agent runtime","scenario":"A research agent repeatedly invokes the same search tool with near-identical arguments. Token consumption rises and the task never reaches a final response.","symptoms":["Same tool called 27 times","Arguments differ only by whitespace","Mission step remains running","Token budget is nearly exhausted"],"timeline":["15:20 — mission starts","15:21 — first search tool call succeeds","15:22 — planner repeats equivalent tool request","15:25 — budget alert fires"],"evidence":[{"id":"agent-trace","title":"Tool execution trace","kind":"trace","content":"search('database index') → 200; search(' database index ') → 200; search('database  index') → 200; repeated 27 times."},{"id":"agent-policy","title":"Agent policy","kind":"configuration","content":"No normalized-argument deduplication, per-tool call budget or no-progress detector is configured."},{"id":"agent-state","title":"Mission state","kind":"state","content":"Step status=running; tool_success_count=27; artifact_count=0; last_progress_at unchanged for 4 minutes."}],"tasks":["Reconstruct the agent execution loop","Identify missing termination conditions","Design per-tool and per-mission budgets","Add idempotency and no-progress detection","Define human escalation behaviour","Write a prevention checklist"],"hints":["Normalize arguments before computing a call fingerprint.","Bound retries and total tool calls independently.","Successful tool responses do not necessarily mean task progress."]},
 "auth-regression-006": {"id":"auth-regression-006","title":"Authorization regression exposes cross-tenant records","severity":"SEV-1","system":"Multi-tenant API","scenario":"A new endpoint retrieves a record by ID but does not verify that the record belongs to the authenticated tenant. A user can infer and request another tenant's resource identifier.","symptoms":["Endpoint returns records by sequential numeric ID","Authorization middleware confirms identity but not ownership","Audit log contains mismatched tenant IDs","No cross-tenant access regression test exists"],"timeline":["11:00 — endpoint deployed","11:15 — security alert detects unusual ID enumeration","11:20 — affected route disabled","11:35 — incident response begins"],"evidence":[{"id":"auth-route","title":"Route handler excerpt","kind":"code-review","content":"record = db.get(Resource, record_id); if not record: 404; return record.payload. No tenant ownership predicate is present."},{"id":"auth-audit","title":"Audit log excerpt","kind":"audit","content":"principal_tenant=tenant-a requested record_id=9021; record_tenant=tenant-b; response_status=200."},{"id":"auth-tests","title":"Test coverage report","kind":"tests","content":"Tests cover unauthenticated access and missing IDs. No test creates two tenants and attempts cross-tenant record access."}],"tasks":["Confirm the authorization boundary and affected data","Assess exposure and containment needs","Identify the missing ownership check","Design tenant-scoped query enforcement","Add cross-tenant negative tests","Write a security incident report"],"hints":["Authentication proves who the caller is; authorization proves what they may access.","Apply tenant predicates in the data access layer, not only the UI.","Test both allowed same-tenant access and denied cross-tenant access."]},
}

class SessionCreate(BaseModel):
    title: str | None = Field(default=None, max_length=180)

class SessionUpdate(BaseModel):
    evidence_refs: list[str] | None = Field(default=None, max_length=20)
    hypothesis: str | None = Field(default=None, max_length=4000)
    root_cause: str | None = Field(default=None, max_length=4000)
    mitigation: str | None = Field(default=None, max_length=4000)
    validation: str | None = Field(default=None, max_length=4000)
    postmortem: str | None = Field(default=None, max_length=12000)
    status: Literal["investigating", "mitigated", "resolved"] | None = None

class MentorRequest(BaseModel):
    mode: Literal["triage", "hypothesis", "mitigation", "validation", "postmortem"] = "triage"
    question: str = Field(default="", max_length=2000)

@router.get("")
def list_incidents(_=Depends(require_local_access)):
    return [{k:v for k,v in item.items() if k not in {"evidence","hints"}} | {"evidence_count":len(item["evidence"])} for item in INCIDENTS.values()]

@router.get("/sessions")
def list_sessions(db: Session=Depends(get_db), _=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="incident_session").order_by(Resource.updated_at.desc()).limit(100)).all()
    return [session_view(row) for row in rows]

@router.get("/{incident_id}")
def incident_detail(incident_id: str, _=Depends(require_local_access)):
    item = INCIDENTS.get(incident_id)
    if not item: raise HTTPException(404, "Incident scenario not found")
    return item

@router.post("/{incident_id}/sessions")
def create_session(incident_id: str, body: SessionCreate, db: Session=Depends(get_db), _=Depends(require_local_access)):
    incident = INCIDENTS.get(incident_id)
    if not incident: raise HTTPException(404, "Incident scenario not found")
    row = Resource(resource_type="incident_session", title=(body.title or incident["title"])[:180], status="investigating", payload={"incident_id":incident_id,"system":incident["system"],"evidence_refs":[],"hypothesis":"","root_cause":"","mitigation":"","validation":"","postmortem":"","created_at":now(),"updated_at":now(),"score":None})
    db.add(row); db.commit(); db.refresh(row)
    return session_view(row)

def session_view(row: Resource) -> dict[str, Any]:
    return {"id":row.id,"title":row.title,"status":row.status,**row.payload}

@router.get("/sessions/{session_id}")
def get_session(session_id: int, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,session_id)
    if not row or row.resource_type!="incident_session": raise HTTPException(404,"Incident session not found")
    return session_view(row)

@router.patch("/sessions/{session_id}")
def update_session(session_id: int, body: SessionUpdate, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,session_id)
    if not row or row.resource_type!="incident_session": raise HTTPException(404,"Incident session not found")
    incident=INCIDENTS.get(row.payload.get("incident_id"))
    if not incident: raise HTTPException(409,"Incident scenario is no longer available")
    data=body.model_dump(exclude_unset=True); target=data.pop("status",None)
    if row.status=="resolved" and (data or target): raise HTTPException(409,"Resolved incident sessions are immutable; create a new investigation for a revised analysis")
    if "evidence_refs" in data:
        allowed={item["id"] for item in incident["evidence"]}
        refs=list(dict.fromkeys(data["evidence_refs"] or []))
        if any(ref not in allowed for ref in refs): raise HTTPException(422,"Evidence reference does not belong to this incident")
        data["evidence_refs"]=refs
    row.payload={**row.payload,**data,"updated_at":now()}
    if target:
        transitions={"investigating":{"mitigated"},"mitigated":{"investigating","resolved"},"resolved":set()}
        if target not in transitions.get(row.status,set()): raise HTTPException(409,f"Invalid incident transition: {row.status} → {target}")
        payload=row.payload
        if target=="mitigated" and (len(payload.get("evidence_refs",[]))<1 or len(payload.get("root_cause","").strip())<30 or len(payload.get("mitigation","").strip())<30):
            raise HTTPException(409,"Mitigation requires at least one evidence reference, a 30-character root cause and a 30-character mitigation plan")
        if target=="resolved":
            required=("hypothesis","root_cause","mitigation","validation","postmortem")
            missing=[key for key in required if len(str(payload.get(key," ")).strip())<30]
            if len(payload.get("evidence_refs",[]))<2 or missing:
                raise HTTPException(409,"Resolution requires at least two evidence references and 30+ characters in hypothesis, root cause, mitigation, validation and postmortem")
            score_parts={"evidence":min(20,len(payload["evidence_refs"])*10),"hypothesis":20 if len(payload["hypothesis"])>=60 else 10,"root_cause":20 if len(payload["root_cause"])>=60 else 10,"mitigation":20 if len(payload["mitigation"])>=60 else 10,"validation_and_postmortem":20 if len(payload["validation"])>=60 and len(payload["postmortem"])>=120 else 10}
            row.payload["score"]={"evidence_completeness":sum(score_parts.values()),"dimensions":score_parts,"interpretation":"Completeness rubric only; it does not independently verify root-cause correctness or production remediation."}
            row.payload["resolved_at"]=now()
        row.status=target
    db.commit();db.refresh(row)
    return session_view(row)

@router.post("/sessions/{session_id}/mentor")
def incident_mentor(session_id: int, body: MentorRequest, db: Session=Depends(get_db), _=Depends(require_local_access)):
    row=db.get(Resource,session_id)
    if not row or row.resource_type!="incident_session": raise HTTPException(404,"Incident session not found")
    incident=INCIDENTS.get(row.payload.get("incident_id"))
    if not incident: raise HTTPException(404,"Incident scenario not found")
    deterministic={"triage":"First establish impact, blast radius, recent changes and the difference between symptoms and causes.","hypothesis":"Write one falsifiable hypothesis. Name the evidence that supports it and the observation that would disprove it.","mitigation":"Prefer a reversible mitigation that reduces user impact while preserving diagnostic evidence. State rollback conditions.","validation":"Define measurable before/after indicators, sample window, regression checks and rollback thresholds.","postmortem":"Structure the report around impact, timeline, root cause, contributing factors, detection, response and corrective actions."}
    result={"mode":body.mode,"guidance":deterministic[body.mode],"follow_up_questions":incident["hints"][:2],"source":"deterministic-incident-coach","limitation":"Guidance is not an independent production diagnosis."}
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            generated=complete_json("You are a cautious SRE incident mentor. Analyze only the supplied synthetic scenario and learner evidence. Do not claim access to production systems or confirm a root cause. Return JSON with guidance (string), follow_up_questions (array), alternative_hypotheses (array), missing_evidence (array).",json.dumps({"incident":incident,"session":row.payload,"mode":body.mode,"question":body.question},ensure_ascii=False),max_tokens=700)
            if isinstance(generated.get("guidance"),str) and generated["guidance"].strip():
                result={**result,"guidance":generated["guidance"][:4000],"follow_up_questions":generated.get("follow_up_questions",[])[:6],"alternative_hypotheses":generated.get("alternative_hypotheses",[])[:5],"missing_evidence":generated.get("missing_evidence",[])[:8],"source":"configured-model-advisory"}
    except Exception:
        pass
    return result
