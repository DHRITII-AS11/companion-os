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
    recent=[{"submission_id":row.id,"course_id":row.payload.get("course_id"),"lesson_id":row.payload.get("lesson_id"),
             "score":row.payload.get("mcq",{}).get("percentage"),"submitted_at":row.payload.get("submitted_at"),
             "coach_feedback":row.payload.get("coach_feedback")} for row in rows[-20:]][::-1]
    latest_comparison=compare_assessment_performance(recent[0]["score"],recent[1]["score"] if len(recent)>1 else None) if recent else None
    return {"overall":{"assessment_count":len(rows),"lesson_count":len(lessons),
                       "latest_attempt_comparison":latest_comparison,
                       "coach_feedback":performance_coach(latest_comparison) if latest_comparison else None},
            "courses":sorted(course_trends,key=lambda item:item["course_id"] or 0),
            "lessons":sorted(lessons,key=lambda item:(item["course_id"] or 0,item["lesson_id"] or 0)),
            "recent_attempts":recent,
            "notice":"Scores compare MCQ percentages, not validated mastery. Different topics and difficulty levels may not be directly equivalent."}
