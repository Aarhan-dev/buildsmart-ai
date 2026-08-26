import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Document, DailyReport
from backend.app.schemas.schemas import DocumentCreate, DocumentResponse, DailyReportCreate, DailyReportResponse

router = APIRouter(prefix="/site-data", tags=["Documents & Daily Reports"])

# Documents
@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(project_id: Optional[int] = None, category: Optional[str] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Document)
    if project_id:
        q = q.filter(Document.project_id == project_id)
    if category:
        q = q.filter(Document.category == category)
    return q.all()

@router.post("/documents", response_model=DocumentResponse)
def create_document(doc_in: DocumentCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    doc = Document(**doc_in.model_dump())
    doc.uploaded_by = current_user.full_name
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted"}

# Daily Reports
@router.get("/daily-reports", response_model=List[DailyReportResponse])
def list_daily_reports(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(DailyReport)
    if project_id:
        q = q.filter(DailyReport.project_id == project_id)
    return q.order_by(DailyReport.date.desc()).all()

@router.post("/daily-reports", response_model=DailyReportResponse)
def create_daily_report(rep_in: DailyReportCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    rep = DailyReport(**rep_in.model_dump())
    rep.created_by_id = current_user.id
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep
