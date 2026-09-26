import os
import uuid
from supabase import create_client
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import or_

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.core.config import settings
from backend.app.models.models import Document, DailyReport
from backend.app.schemas.schemas import (
    DocumentCreate,
    DocumentResponse,
    DailyReportCreate,
    DailyReportResponse,
)

router = APIRouter(
    prefix="/site-data",
    tags=["Documents & Daily Reports"]
)

# ---------------------------------------------------------
# SUPABASE STORAGE
# ---------------------------------------------------------

# Create Supabase client using the service-role key.
# The service-role key must ONLY exist in backend/.env
supabase = create_client(
    settings.SUPABASE_URL,
    settings.SUPABASE_SERVICE_ROLE_KEY
)

# Your public Supabase Storage bucket
SUPABASE_BUCKET = settings.SUPABASE_STORAGE_BUCKET


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def get_file_extension(filename: str) -> str:
    """
    Return a clean uppercase file extension.
    Example:
        blueprint.pdf -> PDF
        plan.dwg -> DWG
    """
    if not filename or "." not in filename:
        return "FILE"

    return filename.rsplit(".", 1)[-1].upper()


def format_file_size(file_size_bytes: int) -> str:
    """
    Convert bytes into a human-readable file size.
    """
    if file_size_bytes >= 1024 * 1024:
        return f"{file_size_bytes / (1024 * 1024):.1f} MB"

    if file_size_bytes >= 1024:
        return f"{file_size_bytes / 1024:.1f} KB"

    return f"{file_size_bytes} B"


def get_public_storage_url(storage_path: str) -> str:
    """
    Get the public URL for a file stored in the public
    Supabase Storage bucket.
    """
    try:
        public_url = supabase.storage.from_(
            SUPABASE_BUCKET
        ).get_public_url(storage_path)

        return public_url
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to generate document URL: {str(exc)}"
        )


def extract_storage_path(file_url: str) -> Optional[str]:
    """
    Extract the Supabase Storage object path from a public URL.

    Expected URL format:

    https://<project>.supabase.co/storage/v1/object/public/<bucket>/<path>

    Returns:
        <path>

    For old/local URLs such as /uploads/documents/file.pdf,
    returns None.
    """

    if not file_url:
        return None

    marker = f"/storage/v1/object/public/{SUPABASE_BUCKET}/"

    if marker in file_url:
        return file_url.split(marker, 1)[1]

    return None


# ---------------------------------------------------------
# DOCUMENTS
# ---------------------------------------------------------

@router.get(
    "/documents",
    response_model=List[DocumentResponse]
)
def list_documents(
    project_id: Optional[str] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Return documents stored in the database.
    The actual files are stored in Supabase Storage.
    """

    q = db.query(Document)

    if project_id and project_id not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        numeric_suffix = clean_pid.replace("proj_", "")
        q = q.filter(
            or_(
                Document.project_id == clean_pid,
                Document.project_id == numeric_suffix
            )
        )

    if category and category != "all":
        q = q.filter(Document.category == category.lower().strip())

    return q.order_by(Document.id.desc()).all()


@router.get(
    "/documents/{doc_id}",
    response_model=DocumentResponse
)
def get_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Return a single document's metadata.
    """

    doc = None
    if str(doc_id).isdigit():
        doc = db.query(Document).filter(Document.id == int(doc_id)).first()
    if not doc:
        doc = db.query(Document).filter(Document.id == doc_id).first()

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return doc


# ---------------------------------------------------------
# DOCUMENT UPLOAD
# ---------------------------------------------------------

@router.post(
    "/documents/upload",
    response_model=DocumentResponse
)
async def upload_document(
    file: UploadFile = File(...),
    project_id: str = Form(...),
    title: str = Form(...),
    category: str = Form("plans"),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Upload a construction/real-estate document.

    Flow:
        Browser
           ↓
        FastAPI
           ↓
        Supabase Storage (buildsmart-documents)
           ↓
        PostgreSQL document metadata
    """

    # -----------------------------------------------------
    # Validate filename
    # -----------------------------------------------------

    original_filename = file.filename or "document"
    safe_filename = os.path.basename(original_filename)

    if not safe_filename:
        safe_filename = "document"

    # -----------------------------------------------------
    # Validate title
    # -----------------------------------------------------

    clean_title = title.strip()

    if not clean_title:
        raise HTTPException(
            status_code=400,
            detail="Document title is required."
        )

    clean_project_id = str(project_id).strip()
    if not clean_project_id or clean_project_id in ("undefined", "null"):
        raise HTTPException(
            status_code=400,
            detail="Valid project ID is required."
        )

    # -----------------------------------------------------
    # File metadata
    # -----------------------------------------------------

    file_extension = get_file_extension(safe_filename)
    unique_filename = f"{uuid.uuid4().hex}_{safe_filename}"
    storage_path = f"projects/{clean_project_id}/documents/{unique_filename}"

    # -----------------------------------------------------
    # Read uploaded file
    # -----------------------------------------------------

    try:
        file_bytes = await file.read()
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Unable to read uploaded file: {str(exc)}"
        )

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is empty."
        )

    file_size_bytes = len(file_bytes)
    size_str = format_file_size(file_size_bytes)

    # -----------------------------------------------------
    # Determine MIME type
    # -----------------------------------------------------

    content_type = file.content_type or "application/octet-stream"

    # -----------------------------------------------------
    # Upload to Supabase Storage (with fallback to local persistent disk)
    # -----------------------------------------------------

    file_url = None
    try:
        if settings.SUPABASE_URL and not settings.SUPABASE_URL.startswith("http://placeholder"):
            try:
                supabase.storage.get_bucket(SUPABASE_BUCKET)
            except Exception:
                try:
                    supabase.storage.create_bucket(SUPABASE_BUCKET, options={"public": True})
                except Exception:
                    pass

            supabase.storage.from_(
                SUPABASE_BUCKET
            ).upload(
                path=storage_path,
                file=file_bytes,
                file_options={
                    "content-type": content_type,
                    "upsert": True,
                },
            )
            file_url = get_public_storage_url(storage_path)
    except Exception as exc:
        print(
            f"[DOCUMENT UPLOAD] Supabase Storage upload failed ({exc}), falling back to local persistent disk..."
        )

    if not file_url:
        doc_dir = os.path.join(settings.UPLOAD_PATH, "documents")
        os.makedirs(doc_dir, exist_ok=True)
        local_file_path = os.path.join(doc_dir, unique_filename)
        with open(local_file_path, "wb") as f:
            f.write(file_bytes)
        file_url = f"/uploads/documents/{unique_filename}"

    # -----------------------------------------------------
    # Get uploader name
    # -----------------------------------------------------

    uploader_name = (
        getattr(current_user, "full_name", "Site Engineer") or "Site Engineer"
    )

    # -----------------------------------------------------
    # Save metadata to PostgreSQL
    # -----------------------------------------------------

    doc = Document(
        project_id=clean_project_id,
        user_id=getattr(current_user, "id", None),
        title=clean_title,
        category=category.lower().strip(),
        file_url=file_url,
        file_type=file_extension,
        file_size=size_str,
        uploaded_by=uploader_name,
    )

    try:
        db.add(doc)
        db.commit()
        db.refresh(doc)
    except Exception as exc:
        db.rollback()
        try:
            supabase.storage.from_(SUPABASE_BUCKET).remove([storage_path])
        except Exception:
            pass

        print(f"[DOCUMENT DATABASE ERROR] Failed to save document metadata: {exc}")
        raise HTTPException(
            status_code=500,
            detail=f"Document was uploaded but its database record could not be saved: {str(exc)}"
        )

    return doc


# ---------------------------------------------------------
# CREATE DOCUMENT METADATA
# ---------------------------------------------------------

@router.post(
    "/documents",
    response_model=DocumentResponse
)
def create_document(
    doc_in: DocumentCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Create a document metadata record.
    """

    doc_data = doc_in.model_dump()
    doc_data["project_id"] = str(doc_data["project_id"]).strip()
    doc = Document(**doc_data)

    doc.user_id = getattr(current_user, "id", None)
    doc.uploaded_by = (
        getattr(current_user, "full_name", "Site Admin") or "Site Admin"
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    return doc


# ---------------------------------------------------------
# DELETE DOCUMENT
# ---------------------------------------------------------

@router.delete("/documents/{doc_id}")
def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Delete document metadata from PostgreSQL and Supabase Storage.
    """

    doc = None
    if str(doc_id).isdigit():
        doc = db.query(Document).filter(Document.id == int(doc_id)).first()
    if not doc:
        doc = db.query(Document).filter(Document.id == doc_id).first()

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if not doc:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # -----------------------------------------------------
    # Determine Supabase Storage path
    # -----------------------------------------------------

    storage_path = extract_storage_path(
        doc.file_url
    )

    # -----------------------------------------------------
    # Delete actual file from Supabase Storage
    # -----------------------------------------------------

    if storage_path:
        try:
            supabase.storage.from_(
                SUPABASE_BUCKET
            ).remove([storage_path])

        except Exception as exc:
            # Log the error but don't prevent the database
            # record from being deleted.
            print(
                f"[DOCUMENT STORAGE DELETE WARNING] "
                f"Could not delete {storage_path}: {exc}"
            )

    # -----------------------------------------------------
    # Delete database record
    # -----------------------------------------------------

    try:
        db.delete(doc)
        db.commit()

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete document: {str(exc)}"
        )

    return {
        "message": "Document deleted successfully",
        "id": doc_id
    }


# ---------------------------------------------------------
# DAILY REPORTS
# ---------------------------------------------------------

@router.get(
    "/daily-reports",
    response_model=List[DailyReportResponse]
)
def list_daily_reports(
    project_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    List daily reports.
    """

    q = db.query(DailyReport)

    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((DailyReport.project_id == num_pid) | (DailyReport.project_id == clean_pid))
        except Exception:
            q = q.filter(DailyReport.project_id == clean_pid)

    return q.order_by(
        DailyReport.date.desc()
    ).all()


@router.post(
    "/daily-reports",
    response_model=DailyReportResponse
)
def create_daily_report(
    rep_in: DailyReportCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Create a daily site report.
    """

    rep = DailyReport(
        **rep_in.model_dump()
    )

    rep.created_by_id = getattr(
        current_user,
        "id",
        None
    )

    db.add(rep)
    db.commit()
    db.refresh(rep)

    return rep