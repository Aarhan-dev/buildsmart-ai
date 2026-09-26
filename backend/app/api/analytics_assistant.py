from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import AIInsight, Notification, ProgressRecord
from backend.app.schemas.schemas import (
    AIInsightResponse, NotificationResponse, AssistantQueryRequest,
    AssistantQueryResponse, ProgressRecordResponse, ProgressRecordCreate
)
from backend.app.services.ai_insights import AIInsightsService
from backend.app.services.ai_assistant import AIAssistantEngine

router = APIRouter(prefix="/intelligence", tags=["AI Insights & Assistant"])

@router.get("/insights", response_model=List[AIInsightResponse])
def get_insights(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(AIInsight)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((AIInsight.project_id == num_pid) | (AIInsight.project_id == clean_pid))
        except Exception:
            q = q.filter(AIInsight.project_id == clean_pid)
    insights = q.order_by(AIInsight.id.desc()).all()
    
    # If no recorded insights, generate dynamically
    if not insights and project_id:
        try:
            num_pid = int(str(project_id).replace("proj_", ""))
            generated = AIInsightsService.generate_project_insights(db, num_pid)
            for g in generated:
                ins = AIInsight(
                    project_id=num_pid,
                    category=g["category"],
                    title=g["title"],
                    insight_text=g["insight_text"],
                    severity=g["severity"],
                    metric_impact=g["metric_impact"],
                    data_source_meta=str(g["data_source_meta"])
                )
                db.add(ins)
            db.commit()
            insights = db.query(AIInsight).filter((AIInsight.project_id == num_pid) | (AIInsight.project_id == clean_pid)).all()
        except Exception:
            pass
        
    return insights

@router.post("/assistant", response_model=AssistantQueryResponse)
def ask_assistant(req: AssistantQueryRequest, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    pid = None
    if req.project_id:
        try:
            pid = int(str(req.project_id).replace("proj_", ""))
        except Exception:
            pid = None
    res = AIAssistantEngine.answer_query(db, req.query, pid)
    return AssistantQueryResponse(**res)

@router.get("/notifications", response_model=List[NotificationResponse])
def get_notifications(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return db.query(Notification).order_by(Notification.id.desc()).limit(20).all()

@router.put("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"message": "Marked read"}

@router.get("/progress", response_model=List[ProgressRecordResponse])
def list_progress_records(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(ProgressRecord)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((ProgressRecord.project_id == num_pid) | (ProgressRecord.project_id == clean_pid))
        except Exception:
            q = q.filter(ProgressRecord.project_id == clean_pid)
    return q.order_by(ProgressRecord.date.asc()).all()

@router.post("/progress", response_model=ProgressRecordResponse)
def create_progress_record(pr_in: ProgressRecordCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    pr = ProgressRecord(**pr_in.model_dump())
    db.add(pr)
    db.commit()
    db.refresh(pr)
    return pr
