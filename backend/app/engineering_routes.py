"""Engineering Arena API: track discovery, code execution, scoring, mentorship and progression."""
import json
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db import get_db
from app.security import require_local_access
from app import engineering_arena as arena
from app.sandbox import SandboxUnavailable, SandboxInputError
from app.daily_os_intelligence import emit_activity_event

router = APIRouter(prefix="/api/v1/engineering-arena", tags=["Engineering Arena"])

class RunRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)
    language: Literal["c", "python", "javascript", "sql"]
    code: str = Field(min_length=1, max_length=64000)
    stdin: str = Field(default="", max_length=12000)
    timeout_seconds: int = Field(default=5, ge=1, le=8)

class SubmitRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)
    language: Literal["c", "python", "javascript", "sql"]
    code: str = Field(min_length=1, max_length=64000)
    explanation: str = Field(default="", max_length=8000)
    approach: str = Field(default="", max_length=4000)

class InterviewStartRequest(BaseModel):
    track_id: str = Field(min_length=1, max_length=40)
    difficulty: Literal["easy","medium","advanced","mixed"] = "medium"
    duration_minutes: Literal[15,30,45,60] = 45

class InterviewAnswerRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)
    language: Literal["c", "python", "javascript", "sql"]
    code: str = Field(min_length=1, max_length=64000)
    explanation: str = Field(default="", max_length=8000)
    approach: str = Field(default="", max_length=4000)

class PatternDiscoveryRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)
    selected_pattern: str = Field(min_length=1, max_length=120)
    reasoning: str = Field(min_length=20, max_length=4000)

class MentorRequest(BaseModel):
    problem_id: str = Field(min_length=1, max_length=80)
    mode: Literal["logic", "example", "pseudocode", "flowchart", "complexity", "debug", "optimize", "review", "interview", "hint"]
    language: Literal["en", "en-IN", "hi", "hi-IN"] = "en-IN"
    code: str = Field(default="", max_length=64000)
    question: str = Field(default="", max_length=8000)
    hint_level: int = Field(default=1, ge=1, le=4)

@router.get("/tracks")
def get_tracks(_=Depends(require_local_access)):
    return arena.tracks()

@router.get("/topics")
def get_topics(_=Depends(require_local_access)):
    return arena.TOPIC_HIERARCHY

@router.get("/problems")
def get_problems(track_id: str | None = None, q: str = "", _=Depends(require_local_access)):
    if track_id and track_id not in {track["id"] for track in arena.TRACKS}: raise HTTPException(404, "Engineering track not found")
    return arena.list_problems(track_id, q[:100])

@router.get("/problems/{problem_id}/editorial")
def get_editorial(problem_id:str,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: return arena.editorial(db,problem_id)
    except ValueError as exc: raise HTTPException(404,str(exc))
    except PermissionError as exc: raise HTTPException(403,str(exc))

@router.get("/problems/{problem_id}")
def get_problem(problem_id: str, _=Depends(require_local_access)):
    try: return arena.get_problem(problem_id)
    except ValueError as exc: raise HTTPException(404, str(exc))

@router.post("/run")
def run_code(body: RunRequest, _=Depends(require_local_access)):
    try: return arena.run_submission(body.problem_id, body.language, body.code, body.stdin, body.timeout_seconds)
    except ValueError as exc: raise HTTPException(422, str(exc))
    except SandboxInputError as exc: raise HTTPException(422, str(exc))
    except SandboxUnavailable as exc: raise HTTPException(503, str(exc))

@router.post("/submit")
def submit_code(body: SubmitRequest, db: Session = Depends(get_db), principal=Depends(require_local_access)):
    try:
        result = arena.submit_solution(db, body.problem_id, body.language, body.code, body.explanation, body.approach)
        problem = arena.PROBLEMS[body.problem_id]
        evaluation = result.get("evaluation", {})
        emit_activity_event(
            db, owner_id=principal["user_id"], source="engineering_arena", activity_type="coding_problem",
            action="solution_submitted", outcome="passed" if result.get("status") == "accepted" else "failed" if result.get("status") in {"wrong_answer", "runtime_or_compile_error"} else "submitted",
            skill_tags=list(dict.fromkeys([*problem.get("prerequisites", []), *problem.get("patterns", []), problem.get("track_id", "engineering")]))[:20],
            score=result.get("functional_score", result.get("score")),
            difficulty=problem.get("difficulty", "unknown"),
            evidence_ref=f"engineering-attempt:{result.get('attempt_id')}",
            idempotency_key=f"engineering-attempt:{result.get('attempt_id')}",
            owner_id=principal["user_id"],
        )
        db.commit()
        return result
    except ValueError as exc: raise HTTPException(422, str(exc))
    except SandboxInputError as exc: raise HTTPException(422, str(exc))
    except SandboxUnavailable as exc: raise HTTPException(503, str(exc))

@router.get("/attempts")
def attempts(problem_id: str | None = None, limit: int = 50, db: Session = Depends(get_db), _=Depends(require_local_access)):
    return arena.attempt_history(db, problem_id, limit)

@router.get("/profile")
def engineering_profile(db: Session = Depends(get_db), _=Depends(require_local_access)):
    return arena.profile(db)

@router.get("/patterns")
def patterns(_=Depends(require_local_access)):
    return [
        {"id":"two-pointers","name":"Two Pointers","topics":["arrays","strings","linked lists"],"signal":"Two indices move through a sequence to reduce nested scans."},
        {"id":"sliding-window","name":"Sliding Window","topics":["arrays","strings"],"signal":"A contiguous range changes incrementally as its boundaries move."},
        {"id":"prefix-sum","name":"Prefix Sum","topics":["arrays","range queries"],"signal":"Many range aggregates share the same precomputed cumulative values."},
        {"id":"hashing","name":"Hashing","topics":["arrays","strings","backend"],"signal":"Fast membership or key lookup is more important than ordering."},
        {"id":"binary-search","name":"Binary Search","topics":["sorted arrays","answer space"],"signal":"A monotonic predicate divides candidates into false and true regions."},
        {"id":"monotonic-stack","name":"Monotonic Stack","topics":["arrays","histograms"],"signal":"Previous/next greater or smaller element queries appear repeatedly."},
        {"id":"graph-traversal","name":"BFS / DFS","topics":["trees","graphs","dependencies"],"signal":"Reachability, connected components or shortest unweighted paths."},
        {"id":"dynamic-programming","name":"Dynamic Programming","topics":["optimization","counting"],"signal":"Overlapping subproblems and optimal substructure are present."},
    ]

@router.get("/daily-challenge")
def get_daily_challenge(db:Session=Depends(get_db),_=Depends(require_local_access)):
    return arena.daily_challenge(db)

@router.post("/daily-challenge/submit")
def submit_daily_challenge(body:SubmitRequest,db:Session=Depends(get_db),principal=Depends(require_local_access)):
    try:
        daily=arena.daily_challenge(db)
        if body.problem_id!=daily["problem"]["id"]: raise HTTPException(422,"Submission does not match today's challenge")
        result=arena.submit_solution(db,body.problem_id,body.language,body.code,body.explanation,body.approach)
        progress=arena.mark_daily_challenge(db,body.problem_id,result)
        problem = arena.PROBLEMS[body.problem_id]
        emit_activity_event(
            db, owner_id=principal["user_id"], source="engineering_arena", activity_type="challenge",
            action="daily_challenge_submitted", outcome="passed" if result.get("status") == "accepted" else "failed" if result.get("status") in {"wrong_answer", "runtime_or_compile_error"} else "submitted",
            skill_tags=list(dict.fromkeys([*problem.get("prerequisites", []), *problem.get("patterns", []), problem.get("track_id", "engineering")]))[:20],
            score=result.get("functional_score", result.get("score")),
            difficulty=problem.get("difficulty", "unknown"),
            evidence_ref=f"daily-challenge:{progress.get('daily_challenge', {}).get('date', 'today')}:attempt:{result.get('attempt_id')}",
            idempotency_key=f"daily-challenge:{progress.get('daily_challenge', {}).get('date', 'today')}:attempt:{result.get('attempt_id')}",
            owner_id=principal["user_id"],
        )
        db.commit()
        return {**result,"daily_progress":progress}
    except ValueError as exc: raise HTTPException(422,str(exc))
    except SandboxInputError as exc: raise HTTPException(422,str(exc))
    except SandboxUnavailable as exc: raise HTTPException(503,str(exc))

@router.post("/interviews")
def create_interview(body:InterviewStartRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: return arena.start_interview(db,body.track_id,body.difficulty,body.duration_minutes)
    except ValueError as exc: raise HTTPException(422,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))

@router.get("/interviews")
def list_interviews(db:Session=Depends(get_db),_=Depends(require_local_access)):
    return arena.interview_history(db)

@router.get("/interviews/{session_id}")
def read_interview(session_id:int,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: return arena.get_interview(db,session_id)
    except ValueError as exc: raise HTTPException(404,str(exc))

@router.post("/interviews/{session_id}/submit")
def submit_interview(session_id:int,body:InterviewAnswerRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    try: return arena.submit_interview_answer(db,session_id,body.problem_id,body.language,body.code,body.approach,body.explanation)
    except ValueError as exc: raise HTTPException(422,str(exc))
    except PermissionError as exc: raise HTTPException(409,str(exc))
    except SandboxInputError as exc: raise HTTPException(422,str(exc))
    except SandboxUnavailable as exc: raise HTTPException(503,str(exc))

@router.post("/mentor")
def mentor(body: MentorRequest, db:Session=Depends(get_db), _=Depends(require_local_access)):
    if arena.has_active_interview(db): raise HTTPException(409,"AI mentor is disabled during a timed interview session")
    try:
        result = arena.mentor(body.problem_id, body.mode, body.language, body.code, body.question, body.hint_level)
        from app.llm import model_is_configured, complete_json, ModelProviderError
        if model_is_configured() and (body.question or body.code) and body.mode not in {"hint", "flowchart"}:
            problem = arena.PROBLEMS[body.problem_id]
            system = ("You are Companion Academy's Socratic engineering mentor. Do not immediately reveal full code. "
                      f"Teach in {'Hindi' if body.language.startswith('hi') else 'English'}. Mode: {body.mode}. "
                      "Ground advice in the supplied problem and learner code. Do not claim you executed code. Return JSON: content, code_highlights (array of positive line numbers), speech_text, speech_cues (array of objects with char_index, at_ms, line_numbers, step_index), emotion, advisory_score (0-100 or null), time_complexity, space_complexity, strengths (array), improvements (array), recommended_approach.")
            user = {"problem": problem["title"], "statement": problem["statement"], "prerequisites": problem["prerequisites"], "patterns": problem["patterns"], "expected_approach": problem["approach"], "learner_code": body.code[:24000], "question": body.question, "language": body.language}
            try:
                generated = complete_json(system, str(user), max_tokens=1100)
                content = generated.get("content")
                if isinstance(content, str) and content.strip() and len(content) <= 10000:
                    speech_text=str(generated.get("speech_text",content))[:10000]
                    code_highlights=[n for n in generated.get("code_highlights",[]) if isinstance(n,int) and 1<=n<=500][:50]
                    raw_cues=generated.get("speech_cues",[])
                    speech_cues=[]
                    if isinstance(raw_cues,list):
                        for cue in raw_cues[:30]:
                            if not isinstance(cue,dict): continue
                            char_index=cue.get("char_index",0);at_ms=cue.get("at_ms",0)
                            if not isinstance(char_index,int) or not isinstance(at_ms,(int,float)): continue
                            speech_cues.append({"char_index":max(0,min(len(speech_text),char_index)),"at_ms":max(0,min(300000,int(at_ms))),"line_numbers":[n for n in cue.get("line_numbers",[]) if isinstance(n,int) and 1<=n<=500][:10] if isinstance(cue.get("line_numbers",[]),list) else [],"step_index":cue.get("step_index") if isinstance(cue.get("step_index"),int) and 0<=cue["step_index"]<30 else None})
                    if not speech_cues:
                        step_count=min(4,len(arena.visualization_steps(body.problem_id)))
                        cue_count=max(len(code_highlights),step_count)
                        for index in range(cue_count):
                            speech_cues.append({"char_index":round((index+1)*len(speech_text)/(cue_count+1)),"at_ms":round((index+1)*max(1000,len(speech_text.split())*350)/(cue_count+1)),"line_numbers":[code_highlights[index]] if index<len(code_highlights) else [],"step_index":index if index<step_count else None})
                    result.update({"content":content,"speech_text":speech_text,"code_highlights":code_highlights,"speech_cues":speech_cues,"source":"configured-model-advisory"})
                    if body.mode == "review":
                        score=generated.get("advisory_score")
                        result["code_review"]={"advisory_score":max(0,min(100,int(score))) if isinstance(score,(int,float)) else None,"time_complexity":str(generated.get("time_complexity","not determined"))[:100],"space_complexity":str(generated.get("space_complexity","not determined"))[:100],"strengths":generated.get("strengths",[])[:8] if isinstance(generated.get("strengths",[]),list) else [],"improvements":generated.get("improvements",[])[:8] if isinstance(generated.get("improvements",[]),list) else [],"recommended_approach":str(generated.get("recommended_approach",""))[:2000],"verification":"AI advisory only; test results remain the functional correctness signal"}
            except (ModelProviderError, ValueError):
                result["model_fallback"] = "Configured model unavailable; curated mentor response returned."
        if "speech_cues" not in result:
            speech_text=str(result.get("speech_text",result.get("content","")))
            steps=arena.visualization_steps(body.problem_id)
            count=min(4,len(steps))
            result["speech_cues"]=[{"char_index":round((i+1)*len(speech_text)/(count+1)),"at_ms":round((i+1)*max(1000,len(speech_text.split())*350)/(count+1)),"line_numbers":[],"step_index":i} for i in range(count)]
        return result
    except ValueError as exc: raise HTTPException(422, str(exc))

@router.get("/visualization/{problem_id}")
def visualization(problem_id: str, _=Depends(require_local_access)):
    try: problem = arena.PROBLEMS[problem_id]
    except KeyError: raise HTTPException(404, "Engineering problem not found")
    examples = problem.get("examples", [])
    return {"problem_id":problem_id,"algorithm":"curated-step-visualization","example":examples[0] if examples else None,"steps":arena.visualization_steps(problem_id),"flowchart":arena._flowchart(problem_id),"pseudocode":arena._pseudo(problem_id),"approach_comparison":arena.APPROACH_COMPARISONS.get(problem_id,[]),"note":"State traces are curated sample walkthroughs; the learner's live code state is not instrumented."}


@router.post("/pattern-discovery")
def pattern_discovery(body:PatternDiscoveryRequest,db:Session=Depends(get_db),_=Depends(require_local_access)):
    if arena.has_active_interview(db): raise HTTPException(409,"Pattern discovery is disabled during a timed interview session")
    problem=arena.PROBLEMS.get(body.problem_id)
    if not problem: raise HTTPException(404,"Engineering problem not found")
    accepted={p.lower() for p in problem.get("patterns",[])}
    pattern_correct=body.selected_pattern.lower() in accepted
    reasoning=body.reasoning.strip()
    keyword_groups={
      "hash":["hash","map","complement","lookup","frequency","count"],
      "sliding window":["window","contiguous","range","deque"],
      "prefix":["prefix","cumulative","range sum"],
      "two pointer":["pointer","sorted","left","right","ends"],
      "monotonic":["monotonic","stack","deque"],
      "binary":["binary","sorted","mid","search"],
      "greedy":["greedy","local","finish time","interval"],
      "dp":["dp","state","subproblem","memo","transition"],
      "bfs":["queue","level","visited"],
      "dijkstra":["priority","non-negative","relax","distance"],
      "recursion":["base case","recursive","memo","backtrack"],
      "merge sort":["divide","merge","split","halves"],
      "trie":["prefix","node","children","trie"],
      "disjoint set":["union","find","component","root"],
      "heap":["heap","priority","root","sift"],
      "bit":["bit","binary","set bit","mask"],
    }
    selected_lower=body.selected_pattern.lower()
    aliases={"complement":"hash","frequency":"hash","two pointers":"two pointer","activity selection":"greedy","shortest path":"dijkstra","breadth-first":"bfs","dynamic programming":"dp","priority queue":"heap"}
    selected_group=next((value for alias,value in aliases.items() if alias in selected_lower),selected_lower)
    group=next((terms for key,terms in keyword_groups.items() if key in selected_group),[])
    matches=sum(1 for term in group if term in reasoning.lower())
    reasoning_score=90 if matches>=2 else 65 if matches==1 else 35
    feedback="Correct pattern choice. Strengthen the explanation by stating the key invariant and why alternatives are less suitable." if pattern_correct and reasoning_score>=60 else "The pattern choice is plausible, but explain the problem signal, data-structure invariant and complexity more precisely." if pattern_correct else "Revisit the problem signals and compare candidate patterns before committing."
    review_method="keyword-rubric"
    try:
        from app.llm import complete_json, model_is_configured
        if model_is_configured():
            review=complete_json("Evaluate a learner's pattern-selection reasoning. Do not reveal a full solution. Return JSON with reasoning_score (0-100), feedback, strengths (array), improvements (array).",json.dumps({"problem":problem["title"],"statement":problem["statement"],"expected_patterns":problem.get("patterns",[]),"selected_pattern":body.selected_pattern,"reasoning":reasoning},ensure_ascii=False),max_tokens=500)
            if isinstance(review.get("reasoning_score"),(int,float)):
                reasoning_score=max(0,min(100,int(review["reasoning_score"])))
                feedback=str(review.get("feedback",feedback))[:2000]
                review_method="configured-model-advisory"
    except Exception:
        pass
    reasoning_accepted=reasoning_score>=60
    correct=pattern_correct and reasoning_accepted
    from app.models import Resource
    from sqlalchemy import select, func
    already=db.scalar(select(Resource).where(Resource.resource_type=="pattern_reward",Resource.title==body.problem_id))
    xp=0
    if correct and not already:
        db.add(Resource(resource_type="pattern_reward",title=body.problem_id,status="earned",payload={"problem_id":body.problem_id,"pattern":body.selected_pattern,"xp":20,"awarded_at":arena._now()}));xp=20
    row=Resource(resource_type="pattern_attempt",title=problem["title"],status="correct" if correct else "needs-review",payload={"problem_id":body.problem_id,"selected_pattern":body.selected_pattern,"pattern_correct":pattern_correct,"reasoning_accepted":reasoning_accepted,"reasoning_score":reasoning_score,"reasoning":reasoning,"expected_patterns":problem.get("patterns",[]),"review_method":review_method,"created_at":arena._now()})
    db.add(row)
    if correct:
        distinct_count=db.scalar(select(func.count(Resource.id)).where(Resource.resource_type=="pattern_reward")) or 0
        if distinct_count + (1 if xp else 0) >= 5 and not db.scalar(select(Resource).where(Resource.resource_type=="engineering_achievement",Resource.title=="pattern-recognizer")):
            db.add(Resource(resource_type="engineering_achievement",title="pattern-recognizer",status="earned",payload={"name":"Pattern Recognizer","unlocked_at":arena._now(),"trigger":"five distinct pattern discoveries"}))
    db.commit()
    return {"correct":correct,"pattern_correct":pattern_correct,"reasoning_score":reasoning_score,"reasoning_accepted":reasoning_accepted,"review_method":review_method,"expected_patterns":problem.get("patterns",[]),"feedback":feedback,"xp_awarded":xp}
