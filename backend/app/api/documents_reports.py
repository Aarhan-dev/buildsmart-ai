import os
import uuid
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.core.config import settings
from backend.app.models.models import Document, DailyReport
from backend.app.schemas.schemas import DocumentCreate, DocumentResponse, DailyReportCreate, DailyReportResponse

router = APIRouter(prefix="/site-data", tags=["Documents & Daily Reports"])

# Documents Directory
DOCS_DIR = os.path.join(settings.UPLOAD_PATH, "documents")
os.makedirs(DOCS_DIR, exist_ok=True)

# ---------------------------------------------------------
# DOCUMENTS
# ---------------------------------------------------------

@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(
    project_id: Optional[int] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    q = db.query(Document)
    if project_id:
        q = q.filter(Document.project_id == project_id)
    if category and category != "all":
        q = q.filter(Document.category == category)
    return q.order_by(Document.id.desc()).all()

@router.get("/documents/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc

@router.post("/documents/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    project_id: int = Form(...),
    title: str = Form(...),
    category: str = Form("plans"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Multipart file upload for construction blueprints, CAD plans, RERA approvals, and contracts.
    Saves file to persistent storage and records metadata in database.
    """
    safe_filename = os.path.basename(file.filename or "document.pdf")
    ext = safe_filename.split(".")[-1].upper() if "." in safe_filename else "PDF"
    unique_filename = f"{uuid.uuid4().hex}_{safe_filename}"
    file_disk_path = os.path.join(DOCS_DIR, unique_filename)

    with open(file_disk_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size_bytes = os.path.getsize(file_disk_path)
    if file_size_bytes >= 1024 * 1024:
        size_str = f"{file_size_bytes / (1024 * 1024):.1f} MB"
    else:
        size_str = f"{file_size_bytes / 1024:.1f} KB"

    file_url = f"/uploads/documents/{unique_filename}"

    uploader_name = getattr(current_user, "full_name", "Site Engineer") or "Site Engineer"

    doc = Document(
        project_id=project_id,
        title=title.strip(),
        category=category.lower().strip(),
        file_url=file_url,
        file_type=ext,
        file_size=size_str,
        uploaded_by=uploader_name
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

@router.post("/documents", response_model=DocumentResponse)
def create_document(
    doc_in: DocumentCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    doc = Document(**doc_in.model_dump())
    doc.uploaded_by = getattr(current_user, "full_name", "Site Admin") or "Site Admin"
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Try removing file from disk if local path
    if doc.file_url and doc.file_url.startswith("/uploads/"):
        rel_path = doc.file_url.replace("/uploads/", "")
        local_path = os.path.join(settings.UPLOAD_PATH, rel_path)
        if os.path.exists(local_path):
            try:
                os.remove(local_path)
            except Exception:
                pass

    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully", "id": doc_id}

# ---------------------------------------------------------
# DAILY REPORTS
# ---------------------------------------------------------

@router.get("/daily-reports", response_model=List[DailyReportResponse])
def list_daily_reports(
    project_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    q = db.query(DailyReport)
    if project_id:
        q = q.filter(DailyReport.project_id == project_id)
    return q.order_by(DailyReport.date.desc()).all()

@router.post("/daily-reports", response_model=DailyReportResponse)
def create_daily_report(
    rep_in: DailyReportCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    rep = DailyReport(**rep_in.model_dump())
    rep.created_by_id = getattr(current_user, "id", None)
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep
