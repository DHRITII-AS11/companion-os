"""Capability-based Academy engine: skill trees, gated stages, projects and proof records."""
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Resource

STAGES = ["understand", "visualize", "explore", "investigate", "solve", "practice", "demonstrate"]
ASSESSMENT_PROBLEMS = {
 "Complexity & Analysis":"two-sum", "Arrays & Strings":"two-sum", "Linked Lists":"reverse-linked-list",
 "Stacks & Queues":"valid-parentheses", "Searching & Sorting":"lower-bound", "Trees & BST":"tree-level-order",
 "Heaps & Hashing":"heap-priority", "Graphs":"graph-bfs", "Dynamic Programming":"climbing-stairs",
 "Backend & REST APIs":"backend-idempotency", "Databases & Data Modeling":"database-active-orders",
 "SQL Querying":"database-active-orders", "Database-backed Application":"backend-idempotency",
 "Frontend Architecture":"autocomplete", "DOM & Browser APIs":"autocomplete", "Deployment & Operations":"system-design-chat",
}
PATHS = [
 {"title":"Full-Stack Web Development","description":"Progress from web foundations to production-ready full-stack applications.","nodes":[
  ("Web Foundations","Build and explain semantic web pages.","beginner",[],"Build a semantic personal profile page.","html"),
  ("HTML Structure & Forms","Create accessible forms and structured documents.","beginner",[0],"Build an accessible registration form.","html"),
  ("CSS Layout & Responsive Design","Use box model, Flexbox, Grid and responsive patterns.","beginner",[0],"Build a responsive landing page.","css"),
  ("JavaScript Fundamentals","Use values, functions, arrays, objects and control flow.","beginner",[1],"Build a browser-based calculator.","javascript"),
  ("DOM & Browser APIs","Create interactive interfaces and manage browser events.","intermediate",[2,3],"Build an interactive task manager.","javascript"),
  ("Async JavaScript & APIs","Use promises, async/await, HTTP and error handling.","intermediate",[4],"Build an API-powered dashboard.","javascript"),
  ("Frontend Architecture","Structure components, state, routing and forms.","intermediate",[5],"Build a multi-page React application.","react"),
  ("Backend & REST APIs","Design routes, validation, authentication boundaries and errors.","intermediate",[5],"Build a versioned REST API.","backend"),
  ("Databases & Data Modeling","Model relational data, constraints, joins and transactions.","intermediate",[7],"Build persistent CRUD with relational data.","database"),
  ("Testing & Quality","Write unit, integration and end-to-end tests.","advanced",[6,8],"Add automated tests and CI checks.","testing"),
  ("Deployment & Operations","Deploy, configure, observe and troubleshoot an application.","advanced",[9],"Deploy a full-stack product with documentation.","devops"),
 ]},
 {"title":"Data Structures & Algorithms","description":"Develop problem-solving ability through implementation, analysis and progressively harder challenges.","nodes":[
  ("Complexity & Analysis","Estimate time and space complexity and compare approaches.","beginner",[],"Benchmark two solutions and explain trade-offs.","dsa"),
  ("Arrays & Strings","Use traversal, two pointers, prefix sums and frequency maps.","beginner",[0],"Build a reusable array problem toolkit.","dsa"),
  ("Linked Lists","Implement singly/doubly linked lists and pointer operations.","beginner",[1],"Implement and test a linked-list library.","dsa"),
  ("Stacks & Queues","Apply LIFO/FIFO structures to parsing and scheduling.","beginner",[1],"Build an expression evaluator.","dsa"),
  ("Searching & Sorting","Implement binary search and comparison-based sorting.","intermediate",[1,0],"Compare sorting algorithms empirically.","dsa"),
  ("Trees & BST","Implement traversals, search, insertion and deletion.","intermediate",[2,4],"Build a visual BST explorer.","dsa"),
  ("Heaps & Hashing","Use priority queues and collision-resolution strategies.","intermediate",[4],"Build a task scheduler using a heap.","dsa"),
  ("Graphs","Represent graphs and implement BFS, DFS and shortest paths.","advanced",[5,6],"Build a route-finding visualizer.","dsa"),
  ("Dynamic Programming","Identify states, transitions and optimized subproblems.","advanced",[7],"Create a DP pattern library with tested solutions.","dsa"),
 ]},
 {"title":"Database Engineering","description":"Move from relational fundamentals to reliable data systems.","nodes":[
  ("Relational Foundations","Understand tables, keys, constraints and relationships.","beginner",[],"Model a student-course database.","database"),
  ("SQL Querying","Write filtering, aggregation, joins and subqueries.","beginner",[0],"Analyze a realistic dataset with SQL.","sql"),
  ("Normalization & Modeling","Apply normalization and document ER relationships.","intermediate",[1],"Design and normalize an application schema.","database"),
  ("Transactions & Indexes","Use ACID transactions and reason about indexes.","intermediate",[2],"Measure query plans before and after indexing.","database"),
  ("Database-backed Application","Integrate migrations, repositories and safe queries.","advanced",[3],"Build a tested database-backed service.","backend"),
 ]},
]


# Track-specific learning trees complement the integrated full-stack path.
PATHS.extend([
 {"title":"Frontend Engineering","description":"Build accessible, responsive, stateful and performant browser interfaces.","nodes":[
  ("Frontend Foundations","Build semantic, accessible browser interfaces and understand the rendering pipeline.","beginner",[],"Build a keyboard-accessible product search page.","frontend"),
  ("State Management","Model UI state with predictable reducers, immutable updates and derived values.","beginner",[0],"Build a multi-item shopping cart with deterministic state transitions.","frontend"),
  ("Browser Performance","Control pagination, duplicate requests, rendering cost and browser responsiveness.","intermediate",[1],"Build an infinite-scroll feed with request deduplication.","frontend"),
  ("UI Quality & Accessibility","Test keyboard navigation, responsive states, error handling and accessibility.","intermediate",[2],"Deliver a responsive, accessible interface with browser-level tests.","frontend"),
  ("Production Frontend Project","Integrate component state, API contracts, performance and release evidence.","advanced",[3],"Ship a production-style storefront with tests and deployment evidence.","frontend"),
 ]},
 {"title":"Backend Engineering","description":"Design robust services, background processing, data contracts and operational safeguards.","nodes":[
  ("HTTP & Service Foundations","Understand request lifecycles, status codes, routing and service boundaries.","beginner",[],"Build a versioned service health and status API.","backend"),
  ("Data Validation & Contracts","Validate inputs, enforce invariants and return deterministic errors.","beginner",[0],"Build a URL-shortening service with stable identifiers.","backend"),
  ("Background Jobs & Retries","Design queues, bounded retries, backoff and dead-letter handling.","intermediate",[1],"Build a retryable background job processor.","backend"),
  ("Reliability & Observability","Add idempotency, timeouts, structured logs, metrics and health checks.","advanced",[2],"Instrument a service and demonstrate recovery from worker failures.","backend"),
  ("Backend Service Project","Integrate persistence, service logic, tests and deployment configuration.","advanced",[3],"Ship a tested service with API documentation and operational runbooks.","backend"),
 ]},
 {"title":"API Engineering","description":"Design stable, secure and reliable APIs for internal and public consumers.","nodes":[
  ("API Design Fundamentals","Define resources, HTTP semantics, validation and consistent error contracts.","beginner",[],"Design a resource-oriented REST API contract.","api"),
  ("Pagination & Versioning","Implement stable pagination, versioning and backwards-compatible contracts.","intermediate",[0],"Build a cursor-paginated API with deterministic continuation.","api"),
  ("Idempotency & Retry Safety","Prevent duplicate side effects under client retries and network failures.","intermediate",[1],"Implement an idempotent payment request endpoint.","api"),
  ("Rate Limiting & Security","Apply authentication, authorization, quotas, validation and abuse controls.","advanced",[2],"Build a rate-limited API with security tests.","api"),
  ("API Platform Project","Combine contracts, pagination, idempotency, security and observability.","advanced",[3],"Ship a versioned API platform with OpenAPI and integration tests.","api"),
 ]},
 {"title":"Machine Learning Engineering","description":"Build reproducible data pipelines, evaluate models and detect leakage before deployment.","nodes":[
  ("Data & Feature Foundations","Inspect datasets, define prediction time and build reliable feature pipelines.","beginner",[],"Create a documented feature pipeline with data-quality checks.","ml"),
  ("Model Evaluation","Compute confusion matrices, precision, recall, F1 and threshold trade-offs.","beginner",[0],"Build a classification evaluation report.","ml"),
  ("Leakage & Validation","Detect target leakage and choose temporal or stratified validation correctly.","intermediate",[1],"Build a leakage detector and reproducible split strategy.","ml"),
  ("Serving & Monitoring","Design model serving, drift checks, latency budgets and rollback strategy.","advanced",[2],"Deploy a model-serving API with monitoring and rollback evidence.","ml"),
  ("ML Pipeline Project","Integrate ingestion, feature processing, training, evaluation and serving.","advanced",[3],"Deliver a reproducible ML pipeline with a model card and test report.","ml"),
 ]},
 {"title":"LLM Engineering","description":"Understand tokenization, context budgeting, structured generation and evaluation.","nodes":[
  ("Tokenization & Model Foundations","Understand tokenization, vocabulary, context windows and inference constraints.","beginner",[],"Build a tokenizer inspection and token-counting tool.","llm"),
  ("Context & Prompt Engineering","Allocate context budgets across instructions, history and retrieved evidence.","beginner",[0],"Build a context-budget allocator with deterministic packing.","llm"),
  ("Structured Outputs & Guardrails","Validate JSON outputs, schemas, tool arguments and refusal boundaries.","intermediate",[1],"Build a structured-output validator with adversarial tests.","llm"),
  ("Model Evaluation & Safety","Evaluate quality, latency, token cost, safety and regression behaviour.","advanced",[2],"Create a repeatable LLM evaluation harness.","llm"),
  ("LLM Product Project","Integrate inference, context management, structured outputs and telemetry.","advanced",[3],"Ship an LLM-backed product with an evaluation report.","llm"),
 ]},
 {"title":"RAG & Knowledge Systems","description":"Build ingestion, chunking, retrieval, ranking and evaluation pipelines.","nodes":[
  ("Document Ingestion & Chunking","Parse source documents and create overlap-aware, traceable chunks.","beginner",[],"Build a document ingestion and chunking pipeline.","rag"),
  ("Embeddings & Retrieval","Understand embedding spaces, similarity search and metadata filters.","intermediate",[0],"Build a semantic retrieval prototype with source attribution.","rag"),
  ("Retrieval Evaluation","Measure Recall@K, Precision@K, MRR and ranking quality.","intermediate",[1],"Build a retrieval evaluation dashboard.","rag"),
  ("RAG Reliability & Security","Handle citations, prompt injection, stale indexes and retrieval failures.","advanced",[2],"Build a guarded RAG pipeline with source-grounded answers.","rag"),
  ("Production RAG Project","Integrate ingestion, retrieval, evaluation, observability and refresh workflows.","advanced",[3],"Deliver a production RAG service with a retrieval-quality report.","rag"),
 ]},
 {"title":"AI Agent Engineering","description":"Build safe agents with planning, tool permissions, memory and controlled orchestration.","nodes":[
  ("Tool Permissions & Safety","Design allowlists, default-deny permissions and explicit approval gates.","beginner",[],"Build a least-privilege tool approval gate.","agents"),
  ("Planning & Dependency Graphs","Represent objectives as tasks and generate dependency-aware execution plans.","intermediate",[0],"Build a deterministic DAG-based agent planner.","agents"),
  ("Memory & State","Persist task context, checkpoints, summaries and recoverable state.","intermediate",[1],"Build a memory-backed agent with checkpoint recovery.","agents"),
  ("Orchestration & Reliability","Coordinate specialist agents, retries, approvals and failure recovery.","advanced",[2],"Build a multi-agent workflow with resumable task execution.","agents"),
  ("Agent System Project","Integrate planning, memory, tool execution, approvals and audit evidence.","advanced",[3],"Deliver a secure agent workflow with replayable execution logs.","agents"),
 ]},
 {"title":"System Design & Infrastructure","description":"Translate requirements into scalable, resilient and observable distributed systems.","nodes":[
  ("Requirements & Estimation","Clarify workloads, constraints, SLOs and capacity estimates.","beginner",[],"Write a requirements and capacity-estimation brief.","system-design"),
  ("Service Boundaries & Data Flow","Define components, APIs, data ownership and asynchronous flows.","intermediate",[0],"Design a multi-channel notification platform.","system-design"),
  ("Reliability & Failure Modes","Model failure domains, retries, idempotency and recovery behaviour.","intermediate",[1],"Create a failure-mode analysis and recovery design.","system-design"),
  ("Scaling & Performance","Design caching, partitioning, load shedding and capacity strategies.","advanced",[2],"Design a resilient multi-tier cache.","system-design"),
  ("System Design Capstone","Produce an end-to-end architecture with trade-offs, security and operational evidence.","advanced",[3],"Complete a reviewed distributed-system architecture dossier.","system-design"),
 ]},
])

ASSESSMENT_PROBLEMS.update({
 "Frontend Foundations":"autocomplete","State Management":"frontend-cart-state","Browser Performance":"frontend-infinite-scroll","UI Quality & Accessibility":"frontend-cart-state","Production Frontend Project":"frontend-infinite-scroll",
 "HTTP & Service Foundations":"backend-idempotency","Data Validation & Contracts":"backend-url-shortener","Background Jobs & Retries":"backend-job-queue","Reliability & Observability":"backend-job-queue","Backend Service Project":"backend-url-shortener",
 "API Design Fundamentals":"api-pagination","Pagination & Versioning":"api-pagination","Idempotency & Retry Safety":"api-idempotency","Rate Limiting & Security":"rate-limiter","API Platform Project":"api-idempotency",
 "Data & Feature Foundations":"ml-temporal-leakage","Model Evaluation":"ml-classification-metrics","Leakage & Validation":"ml-temporal-leakage","Serving & Monitoring":"system-design-cache","ML Pipeline Project":"ml-classification-metrics",
 "Tokenization & Model Foundations":"bpe-tokenizer","Context & Prompt Engineering":"llm-token-budget","Structured Outputs & Guardrails":"llm-structured-output","Model Evaluation & Safety":"llm-evaluation","LLM Product Project":"llm-token-budget",
 "Document Ingestion & Chunking":"rag-chunking","Embeddings & Retrieval":"rag-retrieval-eval","Retrieval Evaluation":"rag-retrieval-eval","RAG Reliability & Security":"rag-retrieval-eval","Production RAG Project":"rag-chunking",
 "Tool Permissions & Safety":"agent-tool-approval","Planning & Dependency Graphs":"agent-planning","Memory & State":"agent-memory","Orchestration & Reliability":"agent-orchestration","Agent System Project":"agent-tool-approval",
 "Requirements & Estimation":"system-design-chat","Service Boundaries & Data Flow":"system-design-notifications","Reliability & Failure Modes":"system-design-notifications","Scaling & Performance":"system-design-cache","System Design Capstone":"system-design-cache",
})

def now(): return datetime.now(timezone.utc).isoformat()
def seed_academy(db: Session, *, commit: bool = True):
    """Seed missing paths/nodes without overwriting a learner's existing progress."""
    existing_paths={r.title:r for r in db.scalars(select(Resource).where(Resource.resource_type=="learning_path")).all()}
    for path in PATHS:
        row=existing_paths.get(path["title"])
        if row is None:
            row=Resource(owner_id=db.info.get("principal_id") or "local",resource_type="learning_path",title=path["title"],payload={"description":path["description"],"node_ids":[],"version":1,"created_at":now()})
            db.add(row); db.flush()
        existing_nodes=db.scalars(select(Resource).where(Resource.resource_type=="skill",Resource.payload["path_id"].as_integer()==row.id)).all()
        by_order={node.payload.get("order"):node for node in existing_nodes}
        for order,(title,objective,level,prereqs,project,domain) in enumerate(path["nodes"]):
            if order in by_order:
                node=by_order[order]
                assessment_problem_id=ASSESSMENT_PROBLEMS.get(title)
                if assessment_problem_id and node.payload.get("assessment_problem_id")!=assessment_problem_id:
                    node.payload={**node.payload,"assessment_problem_id":assessment_problem_id}
                continue
            node=Resource(owner_id=db.info.get("principal_id") or "local",resource_type="skill",title=title,status="locked" if prereqs else "available",payload={"path_id":row.id,"order":order,"objective":objective,"level":level,"prerequisite_indexes":prereqs,"project":project,"domain":domain,"stages":{stage:False for stage in STAGES},"stage_content":stage_content(title,objective,project),"submission":None,"unlocked":not bool(prereqs),"assessment_problem_id":ASSESSMENT_PROBLEMS.get(title),"assessment":None,"xp":100+(order*25)})
            db.add(node); db.flush(); by_order[order]=node
        ordered_ids=[by_order[index].id for index in sorted(by_order)]
        row.payload={**row.payload,"description":path["description"],"node_ids":ordered_ids}
        db.add(row)
    if commit:
        db.commit()

def stage_content(title:str, objective:str, project:str)->dict[str,Any]:
    return {
     "understand":{"prompt":f"Explain {title} in your own words.","why":objective,"deliverable":"A concise explanation and a list of key terms."},
     "visualize":{"prompt":"Draw or trace the mechanism step by step.","why":"Build a mental model before memorizing syntax.","deliverable":"A diagram, trace table or annotated walkthrough."},
     "explore":{"prompt":"Inspect at least two practical uses and one alternative.","why":"Understand where the concept is useful and its trade-offs.","deliverable":"Two use cases and one trade-off."},
     "investigate":{"prompt":"Analyze a realistic engineering problem that needs this capability.","why":objective,"deliverable":"Requirements, constraints, edge cases and acceptance criteria."},
     "solve":{"prompt":"Create a solution plan before coding.","why":"Practice decomposition and approach selection.","deliverable":"Pseudocode, architecture sketch or ordered implementation plan."},
     "practice":{"prompt":"Complete an independent exercise and test edge cases.","why":"Convert recognition into reliable ability.","deliverable":"Working implementation or written solution with tests."},
     "demonstrate":{"prompt":f"Complete this practical project: {project}","why":"Unlocks the next capability only after evidence is submitted and reviewed.","deliverable":"Repository URL or local evidence, README, screenshots/logs and reflection."}}

def get_node(db:Session,node_id:int)->Resource:
    node=db.get(Resource,node_id)
    if not node or node.resource_type!="skill": raise ValueError("Skill node not found")
    return node

def tree(db:Session,path_id:int)->dict:
    path=db.get(Resource,path_id)
    if not path or path.resource_type!="learning_path": raise ValueError("Learning path not found")
    nodes=db.scalars(select(Resource).where(Resource.resource_type=="skill",Resource.payload["path_id"].as_integer()==path_id).order_by(Resource.payload["order"].as_integer())).all()
    completed=sum(n.status=="completed" for n in nodes)
    return {"id":path.id,"title":path.title,"description":path.payload.get("description"),"course_id":path.payload.get("course_id"),"learning_goal":path.payload.get("learning_goal"),"source_document_id":path.payload.get("source_document_id"),"generated_by":path.payload.get("generated_by"),"progress":{"completed":completed,"total":len(nodes),"percent":round(completed/len(nodes)*100) if nodes else 0},"nodes":[node_view(n) for n in nodes]}

def node_view(n:Resource)->dict:
    stages=n.payload.get("stages",{})
    return {"id":n.id,"title":n.title,"status":n.status,"order":n.payload.get("order"),"level":n.payload.get("level"),"objective":n.payload.get("objective"),"project":n.payload.get("project"),"stages":stages,"stage_count":sum(bool(v) for v in stages.values()),"stage_total":len(STAGES),"unlocked":n.payload.get("unlocked",False),"xp":n.payload.get("xp",0),"assessment_problem_id":n.payload.get("assessment_problem_id"),"assessment":n.payload.get("assessment")}

def complete_stage(db:Session,node:Resource,stage:str,evidence:str)->dict:
    if stage not in STAGES: raise ValueError("Unknown learning stage")
    if not node.payload.get("unlocked"): raise PermissionError("This skill is locked. Complete its prerequisites first.")
    if not isinstance(evidence, str) or not evidence.strip(): raise ValueError("Evidence is required to complete a stage")
    if len(evidence.strip()) < 12: raise ValueError("Stage evidence must contain at least 12 characters")
    if len(evidence) > 12000: raise ValueError("Stage evidence cannot exceed 12,000 characters")
    data=dict(node.payload); stages=dict(data.get("stages",{}))
    if stages.get(stage): return node_view(node)  # idempotent retry; never duplicate evidence or award progress twice
    next_stage = next((candidate for candidate in STAGES if not stages.get(candidate)), None)
    if stage=="practice" and node.payload.get("assessment_problem_id") and not (node.payload.get("assessment") or {}).get("verified"):
        raise PermissionError("Pass the linked Engineering Arena challenge and verify it before completing Practice")
    if stage != next_stage: raise PermissionError(f"Complete stages in order. Next required stage: {next_stage}")
    stages[stage]=True
    evidence_log=list(data.get("evidence",[])); evidence_log.append({"stage":stage,"evidence":evidence.strip(),"created_at":now()})
    data.update({"stages":stages,"evidence":evidence_log,"updated_at":now()}); node.payload=data
    if all(stages.get(s) for s in STAGES): node.status="awaiting_review"
    db.commit(); db.refresh(node)
    return node_view(node)


def verify_engineering_assessment(db:Session,node:Resource,problem_id:str)->dict:
    if not node.payload.get("unlocked"): raise PermissionError("This skill is locked")
    expected=node.payload.get("assessment_problem_id")
    if not expected: raise ValueError("This skill has no linked automated assessment")
    if problem_id!=expected: raise ValueError("Assessment problem does not match this skill's linked challenge")
    existing_assessment=node.payload.get("assessment") or {}
    if existing_assessment.get("verified") and existing_assessment.get("problem_id")==problem_id:
        return node_view(node)
    stages=dict(node.payload.get("stages",{}))
    next_stage=next((candidate for candidate in STAGES if not stages.get(candidate)),None)
    if next_stage!="practice": raise PermissionError("Complete the first five learning stages before verifying the Practice assessment")
    from sqlalchemy import desc
    attempt=db.scalar(select(Resource).where(Resource.resource_type=="engineering_attempt",Resource.status=="accepted",Resource.payload["problem_id"].as_string()==problem_id).order_by(desc(Resource.created_at)).limit(1))
    if not attempt: raise PermissionError("No accepted Engineering Arena submission exists for this challenge")
    data=dict(node.payload); data["assessment"]={"verified":True,"problem_id":problem_id,"attempt_id":attempt.id,"verified_at":now(),"score":attempt.payload.get("result",{}).get("score"),"functional_score":attempt.payload.get("result",{}).get("functional_score")}
    stages["practice"]=True; data["stages"]=stages
    evidence=list(data.get("evidence",[])); evidence.append({"stage":"practice","evidence":f"Automated Engineering Arena assessment passed: {problem_id} (attempt {attempt.id}).","created_at":now()}); data["evidence"]=evidence
    node.payload=data; db.commit(); db.refresh(node)
    return node_view(node)


def submit_project(db:Session,node:Resource,repository_url:str|None,summary:str,files:list[str])->dict:
    if node.status != "awaiting_review" or not all(node.payload.get("stages",{}).get(stage) for stage in STAGES):
        raise PermissionError("Complete all seven stages in order before submitting the project")
    if node.payload.get("assessment_problem_id") and not (node.payload.get("assessment") or {}).get("verified"):
        raise PermissionError("The linked Engineering Arena assessment must pass before project submission")
    previous = node.payload.get("submission")
    if previous and previous.get("review_status") == "pending":
        raise PermissionError("A project submission is already awaiting review")
    if previous and previous.get("review_status") == "approved":
        raise PermissionError("This project has already been approved")
    if len(summary.strip())<30: raise ValueError("Project summary must contain at least 30 characters")
    if len(summary) > 12000: raise ValueError("Project summary cannot exceed 12,000 characters")
    if repository_url:
        from urllib.parse import urlparse
        parsed = urlparse(repository_url.strip())
        if parsed.scheme != "https" or parsed.netloc.lower() not in {"github.com", "www.github.com", "gitlab.com", "www.gitlab.com", "bitbucket.org", "www.bitbucket.org"}:
            raise ValueError("Repository URL must be an HTTPS GitHub, GitLab or Bitbucket URL")
    if not isinstance(files, list) or len(files) > 100 or any(not isinstance(item, str) or len(item) > 240 for item in files):
        raise ValueError("Files must be a list of at most 100 path strings (240 characters each)")
    submission={"repository_url":repository_url.strip() if repository_url else None,"summary":summary.strip(),"files":files,"submitted_at":now(),"review_status":"pending","rubric":{"requirements_met":None,"correctness":None,"code_quality":None,"tests":None,"documentation":None},"review_notes":None}
    data=dict(node.payload); data["submission"]=submission; node.payload=data; node.status="awaiting_review"
    db.commit(); db.refresh(node)
    return {"skill":node_view(node),"submission":submission}

def review_project(db:Session,node:Resource, scores:dict[str,int],notes:str)->dict:
    required={"requirements_met","correctness","code_quality","tests","documentation"}
    if set(scores)!=required or any(not isinstance(v,int) or v<0 or v>5 for v in scores.values()): raise ValueError("Provide all five rubric scores from 0 to 5")
    submission = node.payload.get("submission")
    if not submission: raise ValueError("No project submission exists")
    if submission.get("review_status") not in {"pending", "revision_required"}:
        raise PermissionError("Only pending or revision-required submissions can be reviewed")
    if not isinstance(notes, str) or len(notes) > 12000: raise ValueError("Review notes must be text up to 12,000 characters")
    average=sum(scores.values())/len(scores); passed=average>=4 and min(scores.values())>=3
    data=dict(node.payload); sub=dict(data["submission"]); sub.update({"review_status":"approved" if passed else "revision_required","rubric":scores,"score":round(average,2),"review_notes":notes,"reviewed_at":now()}); data["submission"]=sub; node.payload=data
    if passed:
        node.status="completed"; path_id=data["path_id"]
        siblings=db.scalars(select(Resource).where(Resource.resource_type=="skill",Resource.payload["path_id"].as_integer()==path_id)).all()
        for candidate in siblings:
            prereqs=candidate.payload.get("prerequisite_indexes",[])
            if candidate.status=="locked" and all(any(s.payload.get("order")==idx and s.status=="completed" for s in siblings) for idx in prereqs):
                p=dict(candidate.payload); p["unlocked"]=True; candidate.payload=p; candidate.status="available"
    db.commit(); db.refresh(node)
    return {"skill":node_view(node),"submission":sub,"passed":passed,"next_action":"Continue to the next unlocked skill." if passed else "Revise the project against the rubric and resubmit."}

def journey_markdown(db:Session)->str:
    nodes=db.scalars(select(Resource).where(Resource.resource_type=="skill").order_by(Resource.payload["path_id"].as_integer(),Resource.payload["order"].as_integer())).all()
    paths={p.id:p.title for p in db.scalars(select(Resource).where(Resource.resource_type=="learning_path")).all()}
    lines=["# Companion Academy — Learning Journey","","A capability-based record of concepts studied, practical projects and reviewed evidence.",""]
    for n in nodes:
        p=n.payload; lines += [f"## {paths.get(p.get('path_id'),'Learning Path')} / {n.title}",f"- Status: **{n.status}**",f"- Objective: {p.get('objective','')}",f"- Stages: {sum(bool(v) for v in p.get('stages',{}).values())}/7"]
        sub=p.get("submission")
        if sub:
            lines += [f"- Project: {p.get('project','')}",f"- Repository: {sub.get('repository_url') or 'Not provided'}",f"- Review: {sub.get('review_status')}",f"- Summary: {sub.get('summary','')}"]
        lines.append("")
    return "\n".join(lines)
