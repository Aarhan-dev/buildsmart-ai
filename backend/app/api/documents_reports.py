"""Project documents. Files are private; links are signed and expire."""
import mimetypes
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from backend.app.api.media import spool
from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.permissions import Access, memberships, project_access
from backend.app.core.security import get_current_user
from backend.app.models.models import Document, User
from backend.app.models.safety import ProjectProfile
from backend.app.services import storage
from backend.app.services.audit import audit

router = APIRouter(prefix="/site-data", tags=["Documents"])

ALLOWED = {"pdf", "doc", "docx", "xls", "xlsx", "csv", "ppt", "pptx", "txt", "png", "jpg", "jpeg", "webp", "dwg", "dxf", "zip"}
CATEGORIES = {"plans", "contracts", "invoices", "bills", "permits", "certificates", "inspection_reports", "photos", "site_reports"}
COMMERCIAL = {"contracts", "invoices", "bills"}


def resolve(db: Session, user: User, ref: str) -> Access:
    """Accepts the numeric project id or the workspace reference of a project the user belongs to."""
    ref = (ref or "").strip()
    ids = [m.project_id for m in memberships(db, user)]
    row = db.query(ProjectProfile).filter(ProjectProfile.project_id.in_(ids), ProjectProfile.client_ref == ref).first()
    if row:
        return project_access(db, user, row.project_id)
    if ref.isdigit():
        return project_access(db, user, int(ref))
    raise HTTPException(404, "Project not found.")


def _scope(a: Access):
    """Older documents carry the owner's workspace reference; trust it only for files the owner uploaded."""
    return or_(Document.project_id == str(a.project.id),
               and_(Document.project_id == (a.profile.client_ref or "-"), Document.user_id == a.profile.owner_id))


def storage_key(file_url: str) -> str | None:
    if file_url.startswith("projects/"):
        return file_url
    if file_url.startswith("/uploads/documents/"):
        return "legacy/" + Path(file_url).name
    return None


def out(doc: Document, a: Access) -> dict:
    key = storage_key(doc.file_url)
    return {"id": doc.id, "project_id": a.profile.client_ref or str(a.project.id), "title": doc.title, "category": doc.category,
            "file_url": storage.signed_url(key, filename=f"{doc.title}.{(doc.file_type or 'file').lower()}") if key else doc.file_url,
            "file_type": doc.file_type, "file_size": doc.file_size, "shared": bool(doc.shared), "shared_with_contractors": bool(doc.shared_with_contractors),
            "can_delete": a.can("documents.delete") or doc.user_id == a.user.id, "can_share": a.can("documents.delete"), "uploaded_by": doc.uploaded_by, "created_at": doc.created_at}


@router.get("/documents")
def list_documents(project_id: str | None = None, category: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if project_id and project_id not in ("undefined", "null", "all"):
        scopes = [resolve(db, user, project_id)]
    else:
        scopes = [project_access(db, user, m.project_id) for m in memberships(db, user)]
    scopes = [a for a in scopes if a.can("documents.view") or a.can("portal.view")]
    rows = []
    for a in scopes:
        q = db.query(Document).filter(_scope(a))
        if not a.can("documents.view"):
            q = q.filter(Document.shared.is_(True))  # clients see only what was shared with them
        elif a.role == "contractor":
            q = q.filter(or_(Document.shared_with_contractors.is_(True), Document.user_id == user.id))
        elif not a.can("documents.commercial"):
            q = q.filter(Document.category.notin_(COMMERCIAL))
        if category and category != "all":
            q = q.filter(Document.category == category.lower().strip())
        rows += [out(d, a) for d in q.order_by(Document.id.desc()).limit(500)]
    return sorted(rows, key=lambda d: -d["id"])


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...), project_id: str = Form(...), title: str = Form(...), category: str = Form("plans"),
                          db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    a = resolve(db, user, project_id)
    if not a.can("documents.upload"):
        raise HTTPException(403, "Your role on this project does not allow uploading documents.")
    title, category = title.strip()[:255], category.lower().strip()
    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    if not title:
        raise HTTPException(400, "Document title is required.")
    if category not in CATEGORIES:
        raise HTTPException(422, "Unknown document category.")
    if ext not in ALLOWED:
        raise HTTPException(415, f"This file type is not allowed. Use one of: {', '.join(sorted(ALLOWED))}.")
    path = await spool(file, settings.MAX_DOCUMENT_MB)
    try:
        size = path.stat().st_size
        with path.open("rb") as f:
            head = f.read(8)
        if ext == "pdf" and not head.startswith(b"%PDF"):
            raise HTTPException(415, "This file is not a valid PDF.")
        key = storage.new_key(a.project.id, "documents", ext)
        await run_in_threadpool(storage.save_file, key, path)
    finally:
        path.unlink(missing_ok=True)
    doc = Document(project_id=str(a.project.id), user_id=user.id, title=title, category=category, file_url=key, file_type=ext.upper(),
                   file_size=f"{size / 1048576:.1f} MB" if size >= 1048576 else f"{max(1, size // 1024)} KB", uploaded_by=user.full_name)
    db.add(doc)
    audit(db, user, "Document uploaded", "Documents", a.project.id, title)
    db.commit()
    return out(doc, a)


class ShareIn(BaseModel):
    shared: bool | None = None
    shared_with_contractors: bool | None = None


@router.patch("/documents/{doc_id}")
def share_document(doc_id: int, body: ShareIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    for m in memberships(db, user):
        a = project_access(db, user, m.project_id)
        doc = db.query(Document).filter(Document.id == doc_id, _scope(a)).first()
        if doc:
            a.require("documents.delete")
            for k, v in body.model_dump(exclude_none=True).items():
                setattr(doc, k, v)
            audit(db, user, "Document sharing changed", "Documents", a.project.id, doc.title)
            db.commit()
            return out(doc, a)
    raise HTTPException(404, "Document not found.")


@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    for m in memberships(db, user):
        a = project_access(db, user, m.project_id)
        doc = db.query(Document).filter(Document.id == doc_id, _scope(a)).first()
        if doc:
            if not a.can("documents.delete") and doc.user_id != user.id:
                raise HTTPException(403, "Only a project manager or the person who uploaded it can delete this document.")
            storage.delete(storage_key(doc.file_url))
            audit(db, user, "Document deleted", "Documents", a.project.id, doc.title)
            db.delete(doc)
            db.commit()
            return {"message": "Document deleted", "id": doc_id}
    raise HTTPException(404, "Document not found.")
