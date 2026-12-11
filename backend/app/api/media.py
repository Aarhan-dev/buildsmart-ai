"""Photo and video uploads, their analysis jobs, and signed delivery of private files."""
import mimetypes
import tempfile
import uuid
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, RedirectResponse, Response
from sqlalchemy import true
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.database import get_db
from backend.app.core.permissions import accessible_project_ids, project_access, visible_violations
from backend.app.core.security import get_current_user
from backend.app.models.models import User
from backend.app.models.safety import MediaJob, SiteCamera, Violation
from backend.app.services import jobs, storage
from backend.app.services.audit import audit
from backend.app.services.otp_service import SlidingWindowLimiter

router = APIRouter(tags=["Media"])
upload_limiter = SlidingWindowLimiter(60, 3600)
VIDEO_TYPES = {"mp4", "mov", "m4v", "webm", "avi", "mkv"}
INLINE = {"image/jpeg", "image/png", "image/webp", "video/mp4", "video/webm", "video/quicktime", "application/pdf"}


def video_signature_ok(head: bytes) -> bool:
    return head[4:8] == b"ftyp" or head[:4] in (b"\x1aE\xdf\xa3", b"RIFF") or head[4:8] in (b"moov", b"mdat", b"wide", b"free")


async def spool(file: UploadFile, limit_mb: int) -> Path:
    """Stream to disk so a large upload never sits in memory."""
    tmp = tempfile.NamedTemporaryFile(delete=False, dir=settings.UPLOAD_PATH, prefix="incoming-")
    size = 0
    try:
        with tmp:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > limit_mb * 1024 * 1024:
                    raise HTTPException(413, f"This file is larger than the {limit_mb} MB limit.")
                tmp.write(chunk)
        if not size:
            raise HTTPException(422, "This file is empty.")
    except BaseException:
        Path(tmp.name).unlink(missing_ok=True)
        raise
    return Path(tmp.name)


def job_out(job: MediaJob, violations: list[Violation] | None = None) -> dict:
    out = {"id": job.id, "project_id": job.project_id, "kind": job.kind, "filename": job.filename, "size_bytes": job.size_bytes,
           "status": job.status, "progress": job.progress, "error": job.error, "result": job.result, "work_zone": job.work_zone,
           "camera_id": job.camera_id, "created_at": job.created_at, "finished_at": job.finished_at}
    if violations is None and job.result:
        out["result"] = {k: v for k, v in job.result.items() if k not in ("frames", "workers")}  # lists need only the totals
    if violations is not None:
        from backend.app.api.violations import summary
        out["media_url"] = storage.signed_url(job.media_key)
        out["violations"] = [summary(v) for v in violations]
    return out


@router.post("/uploads", status_code=202)
async def upload(file: UploadFile = File(...), project_id: int = Form(...), work_zone: str | None = Form(None),
                 camera_id: int | None = Form(None), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project_access(db, user, project_id, "monitoring.run")
    if camera_id and not db.query(SiteCamera.id).filter(SiteCamera.id == camera_id, SiteCamera.project_id == project_id).first():
        raise HTTPException(404, "Camera not found in this project.")
    if not upload_limiter.hit(str(user.id)):
        raise HTTPException(429, "Too many uploads in the last hour. Please try again later.")
    name = Path(file.filename or "upload").name[:200]
    ext = Path(name).suffix.lower().lstrip(".")
    is_video = ext in VIDEO_TYPES
    path = await spool(file, settings.MAX_VIDEO_MB if is_video else settings.MAX_IMAGE_MB)
    try:
        size = path.stat().st_size
        if is_video:
            with path.open("rb") as f:
                if not video_signature_ok(f.read(16)):
                    raise HTTPException(415, "This does not look like a video file.")
        else:
            # Decide from the content, not the name.
            from PIL import Image
            try:
                with Image.open(path) as im:
                    fmt, (w, h) = im.format, im.size
                    if w * h > 60_000_000:
                        raise HTTPException(413, "This photo has too many pixels.")
                    im.verify()
            except HTTPException:
                raise
            except Exception:  # noqa: BLE001
                raise HTTPException(415, "Upload a JPG, PNG or WebP photo, or an MP4, MOV, WebM, AVI or MKV video.")
            if fmt not in ("JPEG", "PNG", "WEBP"):
                raise HTTPException(415, "Photos must be JPG, PNG or WebP.")
            ext = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}[fmt]
        key = storage.new_key(project_id, "media", ext)
        from fastapi.concurrency import run_in_threadpool
        await run_in_threadpool(storage.save_file, key, path)
    finally:
        path.unlink(missing_ok=True)
    job = MediaJob(id=uuid.uuid4().hex, project_id=project_id, camera_id=camera_id, created_by=user.id,
                   kind="video" if is_video else "image", filename=name, size_bytes=size, media_key=key,
                   content_type=mimetypes.guess_type(f"x.{ext}")[0] or "application/octet-stream", work_zone=work_zone or None)
    db.add(job)
    audit(db, user, "Media uploaded", "Monitoring", project_id, f"Uploaded {name} for analysis")
    db.commit()
    jobs.submit()
    return job_out(job)


@router.get("/uploads")
def list_uploads(project_id: int | None = None, kind: Literal["image", "video"] | None = None, limit: int = 30, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if project_id is not None:
        project_access(db, user, project_id, "cameras.view")
        ids = [project_id]
    else:
        ids = accessible_project_ids(db, user, "cameras.view")
    rows = db.query(MediaJob).filter(MediaJob.project_id.in_(ids), MediaJob.kind == kind if kind else true()).order_by(MediaJob.created_at.desc()).limit(min(limit, 100)).all()
    return [job_out(j) for j in rows]


def _job(db, user, job_id, capability="cameras.view") -> MediaJob:
    job = db.get(MediaJob, job_id)
    if not job:
        raise HTTPException(404, "Upload not found.")
    project_access(db, user, job.project_id, capability)
    return job


@router.get("/uploads/{job_id}")
def get_upload(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = _job(db, user, job_id)
    return job_out(job, visible_violations(db, user).filter(Violation.job_id == job.id).order_by(Violation.id).all())


@router.delete("/uploads/{job_id}")
def delete_upload(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Removes the original file. Violations found in it keep their own evidence image."""
    job = _job(db, user, job_id, "cameras.manage")
    if job.status == "processing":
        raise HTTPException(409, "Wait until the analysis has finished.")
    storage.delete(job.media_key)
    job.media_key = None
    if job.status == "queued":
        job.status, job.error = "failed", "Cancelled."
    audit(db, user, "Media deleted", "Monitoring", job.project_id, f"Deleted the original file {job.filename}")
    db.commit()
    return {"deleted": True}


@router.get("/media/{token}")
def media(token: str):
    """The signed token is the authorisation: it names one file and expires."""
    key, filename = storage.verify_token(token)
    kind = mimetypes.guess_type(key)[0] or "application/octet-stream"
    inline = kind in INLINE
    headers = {"Cache-Control": "private, max-age=3600", "Content-Security-Policy": "default-src 'none'; sandbox"}
    if kind == "application/pdf":
        headers.pop("Content-Security-Policy")  # the browser's PDF viewer does not run in a sandbox
    if settings.STORAGE_PROVIDER == "supabase" and not key.startswith("legacy/"):
        try:
            url = storage.remote_url(key, {"download": filename or True} if not inline else None)
        except Exception:  # noqa: BLE001  the storage service answers "not found" with its own exception type
            raise HTTPException(404, "This file is no longer available.")
        return RedirectResponse(url, 302, headers={"Cache-Control": "private, max-age=600"})
    path = storage.local_path(key)
    if not path.is_file():
        raise HTTPException(404, "This file is no longer available.")
    return FileResponse(path, media_type=kind, headers=headers, filename=filename,
                        content_disposition_type="inline" if inline else "attachment")
