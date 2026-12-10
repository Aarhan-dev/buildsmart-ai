"""Violation records: filtering, review, corrective action, verification, history."""
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.core.clock import day_start, local, to_utc
from backend.app.core.database import get_db
from backend.app.core.permissions import project_access, project_user_ids, visible_violations
from backend.app.core.security import get_current_user
from backend.app.models.models import Project, User
from backend.app.models.safety import MediaJob, ProjectMember, SiteCamera, Violation
from backend.app.services import storage
from backend.app.services.audit import audit
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import (
    ACTION_REQUIRED, CATALOG, SEVERITIES, TRANSITIONS, UNRESOLVED, add_event, notify, raise_violation,
)

router = APIRouter(prefix="/violations", tags=["Violations"])
SEVERITY_ORDER = case({s: i for i, s in enumerate(SEVERITIES)}, value=Violation.severity)


class ActionIn(BaseModel):
    action: Literal["confirm", "reject", "inspect", "assign", "resolve", "close", "return", "reopen"]
    note: str = Field("", max_length=4000)
    assigned_to: int | None = None
    corrective_action: str | None = Field(None, max_length=4000)
    due_date: datetime | None = None
    severity: Literal["low", "medium", "high", "critical"] | None = None


class CommentIn(BaseModel):
    note: str = Field(min_length=1, max_length=4000)


def is_overdue(v: Violation) -> bool:
    return bool(v.due_date and v.status in ACTION_REQUIRED and v.due_date < utcnow())


def summary(v: Violation) -> dict:
    return {"id": v.id, "project_id": v.project_id, "camera_id": v.camera_id, "job_id": v.job_id, "source": v.source,
            "category": v.category, "label": CATALOG[v.category]["label"], "severity": v.severity, "status": v.status,
            "description": v.description, "work_zone": v.work_zone, "confidence": v.confidence, "occurrences": v.occurrences,
            "boxes": v.boxes or [], "video_offset_s": v.video_offset_s, "evidence_url": storage.signed_url(v.evidence_key),
            "first_seen_at": v.first_seen_at, "last_seen_at": v.last_seen_at, "assigned_to": v.assigned_to,
            "due_date": v.due_date, "overdue": is_overdue(v), "escalated": bool(v.escalated_at), "created_at": v.created_at}


def _names(db: Session, ids) -> dict[int, str]:
    return dict(db.query(User.id, User.full_name).filter(User.id.in_({i for i in ids if i})).all())


def filtered(db: Session, user: User, project_id=None, status=None, severity=None, category=None, camera_id=None, source=None,
             assigned_to=None, work_zone=None, overdue=None, search=None, date_from=None, date_to=None):
    q = visible_violations(db, user, project_id)
    if status:
        wanted = []
        for s in status.split(","):
            wanted += UNRESOLVED if s == "open" else [s]
        q = q.filter(Violation.status.in_(wanted))
    if severity:
        q = q.filter(Violation.severity.in_(severity.split(",")))
    if category:
        q = q.filter(Violation.category.in_(category.split(",")))
    if camera_id:
        q = q.filter(Violation.camera_id == camera_id)
    if source:
        q = q.filter(Violation.source.in_(source.split(",")))
    if assigned_to:
        q = q.filter(Violation.assigned_to == (user.id if assigned_to == "me" else int(assigned_to)))
    if work_zone:
        q = q.filter(Violation.work_zone == work_zone)
    if overdue:
        q = q.filter(Violation.status.in_(ACTION_REQUIRED), Violation.due_date < utcnow())
    if date_from:
        q = q.filter(Violation.created_at >= day_start(date_from.date()))
    if date_to:
        q = q.filter(Violation.created_at < day_start(date_to.date() + timedelta(days=1)))
    if search:
        term = search.strip().lstrip("#")
        labels = [k for k, v in CATALOG.items() if term.lower() in v["label"].lower()]
        clauses = [Violation.category.in_(labels), Violation.description.ilike(f"%{term}%"), Violation.work_zone.ilike(f"%{term}%")]
        if term.isdigit():
            clauses.append(Violation.id == int(term))
        q = q.filter(or_(*clauses))
    return q


@router.get("")
def list_violations(project_id: int | None = None, status: str | None = None, severity: str | None = None, category: str | None = None,
                    camera_id: int | None = None, source: str | None = None, assigned_to: str | None = Query(None, pattern=r"^(me|\d+)$"),
                    work_zone: str | None = None, overdue: bool = False, search: str | None = Query(None, max_length=100),
                    date_from: datetime | None = None, date_to: datetime | None = None,
                    sort: Literal["newest", "oldest", "severity", "due"] = "newest", skip: int = Query(0, ge=0),
                    limit: int = Query(25, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = filtered(db, user, project_id, status, severity, category, camera_id, source, assigned_to, work_zone, overdue, search, date_from, date_to)
    total = q.count()
    order = {"newest": [Violation.id.desc()], "oldest": [Violation.id.asc()], "severity": [SEVERITY_ORDER.desc(), Violation.id.desc()],
             "due": [Violation.due_date.is_(None), Violation.due_date, Violation.id.desc()]}[sort]
    rows = q.order_by(*order).offset(skip).limit(limit).all()
    names = _names(db, [v.assigned_to for v in rows])
    projects = dict(db.query(Project.id, Project.name).filter(Project.id.in_({v.project_id for v in rows})).all())
    cams = dict(db.query(SiteCamera.id, SiteCamera.name).filter(SiteCamera.id.in_({v.camera_id for v in rows if v.camera_id})).all())
    return {"total": total, "items": [summary(v) | {"assignee": names.get(v.assigned_to), "project_name": projects.get(v.project_id),
                                                    "camera_name": cams.get(v.camera_id)} for v in rows]}


async def _photo(file: UploadFile | None, project_id: int, folder: str) -> str | None:
    if not file or not file.filename:
        return None
    import io
    from fastapi.concurrency import run_in_threadpool
    from backend.app.services.vision.detector import load_image
    from backend.app.services.vision.recorder import jpeg
    data = await file.read(settings.MAX_IMAGE_MB * 1024 * 1024 + 1)
    if len(data) > settings.MAX_IMAGE_MB * 1024 * 1024:
        raise HTTPException(413, f"Photos can be up to {settings.MAX_IMAGE_MB} MB.")
    try:
        clean = await run_in_threadpool(lambda: jpeg(load_image(io.BytesIO(data)), 1920, 88))  # re-encoding drops GPS metadata
    except Exception:  # noqa: BLE001
        raise HTTPException(415, "Attach a JPG, PNG or WebP photo.")
    return await run_in_threadpool(storage.save, storage.new_key(project_id, folder, "jpg"), clean)


@router.post("", status_code=201)
async def report_violation(project_id: int = Form(...), category: str = Form(...), severity: str = Form(...),
                           description: str = Form(..., min_length=3, max_length=4000), work_zone: str | None = Form(None),
                           photo: UploadFile | None = File(None), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Report something a person saw. It starts as confirmed if the reporter may review, otherwise it needs review."""
    a = project_access(db, user, project_id, "violations.report")
    if category not in CATALOG or severity not in SEVERITIES:
        raise HTTPException(422, "Choose a category and a severity.")
    key = await _photo(photo, project_id, "evidence")
    v = raise_violation(db, project=a.project, safety_config=a.profile.safety, actor=user, source="manual", category=category,
                        severity=severity, description=description.strip(), work_zone=work_zone or None, evidence_key=key,
                        reported_by=user.id, status="confirmed" if a.can("violations.review") else "needs_review")
    audit(db, user, "Violation reported", "Safety", project_id, CATALOG[category]["label"], "Violation", v.id)
    db.commit()
    return detail(v.id, db, user)


@router.get("/{violation_id}")
def detail(violation_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    v = visible_violations(db, user).filter(Violation.id == violation_id).first()
    if not v:
        raise HTTPException(404, "Violation not found.")
    a = project_access(db, user, v.project_id)
    names = _names(db, [v.assigned_to, v.reported_by, v.reviewed_by, v.resolved_by, v.verified_by])
    cam = db.get(SiteCamera, v.camera_id) if v.camera_id else None
    job = db.get(MediaJob, v.job_id) if v.job_id else None
    actions = [name for name, (_, cap) in TRANSITIONS[v.status].items() if a.can(cap) and _allowed_for(a, v, name)]
    return summary(v) | {
        "project_name": a.project.name, "camera_name": cam.name if cam else None, "upload_name": job.filename if job else None,
        "model_version": v.model_version, "verified_frames": v.verified_frames, "evidence_purged_at": v.evidence_purged_at,
        "assignee": names.get(v.assigned_to), "reporter": names.get(v.reported_by), "reviewer": names.get(v.reviewed_by),
        "reviewed_at": v.reviewed_at, "corrective_action": v.corrective_action, "resolver": names.get(v.resolved_by),
        "resolved_at": v.resolved_at, "resolution_notes": v.resolution_notes, "verifier": names.get(v.verified_by),
        "closed_at": v.closed_at, "actions": actions, "can_comment": a.can("violations.comment"),
        "can_escalate": a.can("violations.assign") and v.status in UNRESOLVED and not v.escalated_at,
        "events": [{"id": e.id, "actor": e.actor_name, "action": e.action, "from": e.from_status, "to": e.to_status, "note": e.note,
                    "attachment_url": storage.signed_url(e.attachment_key), "at": e.created_at} for e in v.events]}


def _allowed_for(a, v: Violation, action: str) -> bool:
    # People who only carry out work may resolve what is assigned to them, nothing else.
    if action == "resolve" and a.role in ("contractor", "site_supervisor"):
        return v.assigned_to == a.user.id
    return True


@router.post("/{violation_id}/actions")
def act(violation_id: int, body: ActionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    visible = visible_violations(db, user).filter(Violation.id == violation_id).first()
    if not visible:
        raise HTTPException(404, "Violation not found.")
    v = db.query(Violation).filter(Violation.id == violation_id).populate_existing().with_for_update().one()
    a = project_access(db, user, v.project_id)
    step = TRANSITIONS[v.status].get(body.action)
    if not step:
        raise HTTPException(409, "This violation has already moved on. Reload it to see the current status.")
    target, capability = step
    a.require(capability)
    if not _allowed_for(a, v, body.action):
        raise HTTPException(403, "Only the person responsible can resolve this violation.")
    before, note, now = v.status, body.note.strip(), utcnow()
    if body.action in ("reject", "return", "reopen") and not note:
        raise HTTPException(422, "Add a short reason.")

    if body.action == "assign":
        if not body.assigned_to or not (body.corrective_action or v.corrective_action):
            raise HTTPException(422, "Choose a responsible person and describe the corrective action.")
        member = db.query(ProjectMember).filter(ProjectMember.project_id == v.project_id, ProjectMember.user_id == body.assigned_to).first()
        if not member or member.role == "viewer":
            raise HTTPException(422, "Choose a project member who can carry out the work.")
        due = to_utc(body.due_date) if body.due_date else v.due_date
        if body.due_date and due < now - timedelta(days=1):
            raise HTTPException(422, "The due date is in the past.")
        v.assigned_to, v.due_date, v.overdue_notified_at = body.assigned_to, due, None
        v.corrective_action = (body.corrective_action or v.corrective_action).strip()
        name = _names(db, [v.assigned_to])[v.assigned_to]
        note = f"{name}: {v.corrective_action}" + (f" Due {local(due):%d %b %Y}." if due else "") + (f"\n{note}" if note else "")
        notify(db, [v.assigned_to], kind="assigned", violation=v, exclude=user.id, title=f"Assigned to you: {CATALOG[v.category]['label']}",
               body=v.corrective_action)
    elif body.action == "resolve":
        if not note:
            raise HTTPException(422, "Describe what was done.")
        v.resolved_by, v.resolved_at, v.resolution_notes = user.id, now, note
        notify(db, project_user_ids(db, v.project_id, "violations.verify"), kind="resolved", violation=v, exclude=user.id,
               title=f"Ready to verify: {CATALOG[v.category]['label']}", body=note)
    elif body.action == "close":
        v.verified_by, v.closed_at = user.id, now
    elif body.action == "return":
        v.resolved_by = v.resolved_at = v.resolution_notes = None
        if not v.assigned_to:
            target = "confirmed"
        notify(db, [v.assigned_to], kind="returned", violation=v, exclude=user.id, title=f"Not accepted: {CATALOG[v.category]['label']}", body=note)
    elif body.action == "reopen":
        v.closed_at = v.verified_by = v.resolved_at = v.resolved_by = v.resolution_notes = None
    else:  # confirm, reject, inspect
        v.reviewed_by, v.reviewed_at = user.id, now
        if body.action == "inspect":
            notify(db, project_user_ids(db, v.project_id, "inspections.perform"), kind="inspect", violation=v, exclude=user.id,
                   title=f"Check on site: {CATALOG[v.category]['label']}", body=note)
    if body.severity and body.severity != v.severity and a.can("violations.review"):
        add_event(v, user, "severity", from_status=before, to_status=before, note=f"{v.severity} to {body.severity}")
        v.severity = body.severity
    v.status = target
    add_event(v, user, body.action, from_status=before, to_status=target, note=note or None)
    audit(db, user, "Violation updated", "Safety", v.project_id,
          f"{CATALOG[v.category]['label']} #{v.id}: {before.replace('_', ' ')} to {target.replace('_', ' ')}", "Violation", v.id)
    db.commit()
    return detail(violation_id, db, user)


@router.post("/{violation_id}/comments")
async def comment(violation_id: int, note: str = Form("", max_length=4000), photo: UploadFile | None = File(None),
                  db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    v = visible_violations(db, user).filter(Violation.id == violation_id).first()
    if not v:
        raise HTTPException(404, "Violation not found.")
    project_access(db, user, v.project_id, "violations.comment")
    key = await _photo(photo, v.project_id, "attachments")
    if not note.strip() and not key:
        raise HTTPException(422, "Write a comment or attach a photo.")
    add_event(v, user, "comment", from_status=v.status, to_status=v.status, note=note.strip() or None, attachment_key=key)
    notify(db, [v.assigned_to, v.reviewed_by], kind="comment", violation=v, exclude=user.id,
           title=f"New comment: {CATALOG[v.category]['label']}", body=note.strip()[:300])
    db.commit()
    return detail(violation_id, db, user)


@router.post("/{violation_id}/escalate")
def escalate(violation_id: int, body: CommentIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    v = visible_violations(db, user).filter(Violation.id == violation_id).first()
    if not v:
        raise HTTPException(404, "Violation not found.")
    project_access(db, user, v.project_id, "violations.assign")
    if v.status not in UNRESOLVED or v.escalated_at:
        raise HTTPException(409, "This violation cannot be escalated.")
    v.escalated_at = utcnow()
    add_event(v, user, "escalate", from_status=v.status, to_status=v.status, note=body.note)
    notify(db, project_user_ids(db, v.project_id, "project.edit"), kind="escalated", violation=v, exclude=user.id,
           title=f"Escalated: {CATALOG[v.category]['label']}", body=body.note)
    db.commit()
    return detail(violation_id, db, user)
