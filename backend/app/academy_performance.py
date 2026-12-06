"""Learner-facing Academy performance trends across lessons and courses."""
from __future__ import annotations
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Resource
from app.security import require_local_access
from app.academy_intelligence import compare_assessment_performance, performance_coach

router=APIRouter(prefix="/api/v1/academy/performance",tags=["Academy Performance"])
@router.get("")
def performance(db:Session=Depends(get_db),principal=Depends(require_local_access)):
    rows=db.scalars(select(Resource).where(Resource.resource_type=="academy_assessment_submission",
        Resource.owner_id==principal["user_id"]).order_by(Resource.created_at.asc())).all()
    grouped=defaultdict(list)
    for row in rows:
        payload=row.payload or {}; mcq=payload.get("mcq") or {}
        score=mcq.get("percentage")
        if isinstance(score,(int,float)):
            grouped[(payload.get("course_id"),payload.get("lesson_id"))].append({
                "submission_id":row.id,"score":float(score),"submitted_at":payload.get("submitted_at"),
                "difficulty":payload.get("difficulty","unknown"),"adaptive_plan":payload.get("adaptive_plan",{})})
    lessons=[]; courses=defaultdict(list)
    for (course_id,lesson_id),attempts in grouped.items():
        attempts.sort(key=lambda item:item.get("submitted_at") or "")
        latest=attempts[-1]; previous=attempts[-2]["score"] if len(attempts)>1 else None
        comparison=compare_assessment_performance(latest["score"],previous)
        lessons.append({"course_id":course_id,"lesson_id":lesson_id,"attempt_count":len(attempts),
                        "latest_score":latest["score"],"comparison":comparison,
                        "weak_concepts":latest["adaptive_plan"].get("weak_concepts",[])})
        courses[course_id].append((latest["score"],previous))
    course_trends=[]
    for course_id,values in courses.items():
        comparable=[item for item in values if item[1] is not None]
        current_values=[item[0] for item in comparable] if comparable else [item[0] for item in values]
        current=sum(current_values)/len(current_values)
        previous_values=[item[1] for item in comparable]
        previous=sum(previous_values)/len(previous_values) if previous_values else None
        course_trends.append({"course_id":course_id,"latest_average":round(current,1),
                              "previous_average":round(previous,1) if previous is not None else None,
                              "delta":round(current-previous,1) if previous is not None else None,
                              "direction":"baseline" if previous is None else "improved" if current>previous else "declined" if current<previous else "unchanged",
                              "lessons_with_history":len(previous_values),"lessons_assessed":len(values)})
    evidence_rows=db.scalars(select(Resource).where(Resource.resource_type=="academy_homework_evidence",
        Resource.owner_id==principal["user_id"]).order_by(Resource.created_at.asc())).all()
    skill_evidence=defaultdict(lambda:{"types":set(),"judgements":[],"mcq_scores":[],"reviewed_artifacts":0,"reviewed_scores":[]})
    for row in rows:
        payload=row.payload or {}; key=(payload.get("course_id"),payload.get("lesson_id"))
        item=skill_evidence[key]
        if isinstance(payload.get("mcq"),dict):
            item["types"].add("mcq")
            item["mcq_scores"].append(payload["mcq"].get("percentage",0))
        if payload.get("written_answers"): item["types"].add("written")
        if payload.get("homework_submissions"): item["types"].add("text_homework")
        review=payload.get("review") or {}
        if review.get("judgement"):
            item["judgements"].append(review["judgement"])
            item["reviewed_artifacts"]+=1
            dimensions=review.get("dimension_scores") or {}
            if isinstance(dimensions,dict) and dimensions and all(type(value)is int and 0<=value<=4 for value in dimensions.values()):
                item["reviewed_scores"].append({"score":round(sum(dimensions.values())/len(dimensions)/4*100,1),
                    "dimensions":dimensions,"reviewed_at":review.get("reviewed_at"),"judgement":review["judgement"]})
    for row in evidence_rows:
        payload=row.payload or {}; key=(payload.get("course_id"),payload.get("lesson_id"))
        item=skill_evidence[key]
        mime=payload.get("mime_type","")
        modality=("image" if mime.startswith("image/") else "video" if mime.startswith("video/") else
                  "audio" if mime.startswith("audio/") else "document" if mime in {"application/pdf","application/vnd.openxmlformats-officedocument.wordprocessingml.document","application/vnd.openxmlformats-officedocument.presentationml.presentation","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","application/rtf","text/csv","text/html","application/x-ipynb+json"} else "code_or_text")
        item["types"].add(modality)
        review=payload.get("review") or {}
        if review.get("judgement"):
            item["judgements"].append(review["judgement"])
            item["reviewed_artifacts"]+=1
            dimensions=review.get("dimension_scores") or {}
            if isinstance(dimensions,dict) and dimensions and all(type(value)is int and 0<=value<=4 for value in dimensions.values()):
                item["reviewed_scores"].append({"score":round(sum(dimensions.values())/len(dimensions)/4*100,1),
                    "dimensions":dimensions,"reviewed_at":review.get("reviewed_at"),"judgement":review["judgement"]})
    skill_model=[]
    for (course_id,lesson_id),item in skill_evidence.items():
        judgements=item["judgements"]
        independent_types=item["types"]-{"mcq"}
        meets="meets" in judgements
        partial="partially_meets" in judgements
        verified=meets and bool(independent_types) and len(item["types"])>=2
        status="demonstrated_with_reviewed_evidence" if verified else "partial_evidence" if partial or independent_types else "assessment_only"
        reviewed_scores=sorted(item["reviewed_scores"],key=lambda value:value.get("reviewed_at") or "")
        reviewed_comparison=None
        if reviewed_scores:
            latest_review=reviewed_scores[-1]
            comparable_previous=next((value for value in reversed(reviewed_scores[:-1])
                if set(value["dimensions"])==set(latest_review["dimensions"])),None)
            reviewed_comparison=compare_assessment_performance(latest_review["score"],comparable_previous["score"] if comparable_previous else None)
        skill_model.append({"course_id":course_id,"lesson_id":lesson_id,"evidence_types":sorted(item["types"]),
            "reviewed_artifact_count":item["reviewed_artifacts"],"review_judgements":judgements,
            "average_mcq_score":round(sum(item["mcq_scores"])/len(item["mcq_scores"]),1) if item["mcq_scores"] else None,
            "reviewed_work_comparison":reviewed_comparison,
            "evidence_status":status,"mastery_claim":False,
            "notice":"This evidence summary is advisory. A reviewed artifact plus independent evidence is stronger than quiz completion, but is not an accredited or universally calibrated mastery certification."})
    recent=[{"submission_id":row.id,"course_id":row.payload.get("course_id"),"lesson_id":row.payload.get("lesson_id"),
             "score":row.payload.get("mcq",{}).get("percentage"),"submitted_at":row.payload.get("submitted_at"),
             "coach_feedback":row.payload.get("coach_feedback")} for row in rows[-20:]][::-1]
    latest_comparison=None
    latest_weak_concepts=[]
    if rows:
        latest_payload=rows[-1].payload or {}
        latest_weak_concepts=(latest_payload.get("adaptive_plan") or {}).get("weak_concepts", [])
        latest_key=(latest_payload.get("course_id"),latest_payload.get("lesson_id"))
        previous_same_lesson=next((row for row in reversed(rows[:-1])
            if (row.payload or {}).get("course_id")==latest_key[0]
            and (row.payload or {}).get("lesson_id")==latest_key[1]
            and isinstance((row.payload or {}).get("mcq"),dict)
            and isinstance((row.payload or {}).get("mcq",{}).get("percentage"),(int,float))),None)
        latest_score=(latest_payload.get("mcq") or {}).get("percentage")
        if isinstance(latest_score,(int,float)):
            previous_score=((previous_same_lesson.payload or {}).get("mcq") or {}).get("percentage") if previous_same_lesson else None
            latest_comparison=compare_assessment_performance(latest_score,previous_score)
    return {"overall":{"assessment_count":len(rows),"lesson_count":len(lessons),
                       "latest_attempt_comparison":latest_comparison,
                       "coach_feedback":performance_coach(latest_comparison, latest_weak_concepts) if latest_comparison else None},
            "courses":sorted(course_trends,key=lambda item:item["course_id"] or 0),
            "skill_evidence":sorted(skill_model,key=lambda item:(item["course_id"] or 0,item["lesson_id"] or 0)),
            "lessons":sorted(lessons,key=lambda item:(item["course_id"] or 0,item["lesson_id"] or 0)),
            "recent_attempts":recent,
            "notice":"Scores compare MCQ percentages, not validated mastery. Different topics and difficulty levels may not be directly equivalent."}
