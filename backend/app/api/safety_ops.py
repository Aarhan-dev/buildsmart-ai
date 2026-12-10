"""Inspections, notifications, dashboard and reports."""
import csv
import io
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from backend.app.api.cameras import effective_status
from backend.app.api.violations import filtered, is_overdue, summary
from backend.app.core.clock import day_start, local, to_utc, today, zone_name
from backend.app.core.database import get_db
from backend.app.core.permissions import (
    accessible_project_ids, memberships, project_access, visible_violations,
)
from backend.app.core.security import get_current_user
from backend.app.models.models import Project, User
from backend.app.models.safety import (
    Inspection, ProjectMember, SiteCamera, UserNotification, Violation, ViolationEvent,
)
from backend.app.services.audit import audit
from backend.app.services.otp_service import utcnow
from backend.app.services.safety import ACTION_REQUIRED, CATALOG, SEVERITIES, UNRESOLVED, notify

router = APIRouter(tags=["Safety operations"])
DEFAULT_CHECKLIST = ["Protective equipment worn in all work areas", "Edges and openings protected", "Scaffolds tagged and in date",
                     "Ladders secured", "Access routes clear", "Electrical panels closed and dry", "Fire extinguishers reachable",
                     "Restricted zones marked"]


# --------------------------------------------------------------------------- inspections
class InspectionIn(BaseModel):
    project_id: int
    title: str = Field(min_length=2, max_length=200)
    work_zone: str | None = Field(None, max_length=120)
    scheduled_for: datetime
    assigned_to: int | None = None
    checklist: list[str] = Field(default_factory=lambda: list(DEFAULT_CHECKLIST), min_length=1, max_length=60)


class CheckResult(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    result: Literal["pass", "fail", "na"] | None = None
    note: str = Field("", max_length=1000)


class InspectionComplete(BaseModel):
    checklist: list[CheckResult] = Field(min_length=1, max_length=60)
    summary: str = Field("", max_length=4000)


def inspection_out(i: Inspection, names: dict, projects: dict) -> dict:
    results = Counter(c.get("result") for c in i.checklist)
    return {"id": i.id, "project_id": i.project_id, "project_name": projects.get(i.project_id), "title": i.title, "work_zone": i.work_zone,
            "scheduled_for": i.scheduled_for, "assigned_to": i.assigned_to, "assignee": names.get(i.assigned_to), "status": i.status,
            "overdue": i.status == "scheduled" and i.scheduled_for < utcnow() - timedelta(days=1), "checklist": i.checklist,
            "passed": results["pass"], "failed": results["fail"], "summary": i.summary, "completed_by": names.get(i.completed_by),
            "completed_at": i.completed_at}


def _inspections(db, rows):
    names = dict(db.query(User.id, User.full_name).filter(User.id.in_({x for i in rows for x in (i.assigned_to, i.completed_by) if x})).all())
    projects = dict(db.query(Project.id, Project.name).filter(Project.id.in_({i.project_id for i in rows})).all())
    return [inspection_out(i, names, projects) for i in rows]


@router.get("/inspections")
def list_inspections(project_id: int | None = None, status: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if project_id is not None:
        project_access(db, user, project_id)
        ids = [project_id]
    else:
        ids = accessible_project_ids(db, user)
    q = db.query(Inspection).filter(Inspection.project_id.in_(ids))
    if status:
        q = q.filter(Inspection.status == status)
    return _inspections(db, q.order_by(Inspection.scheduled_for.desc()).limit(200).all())


@router.post("/inspections", status_code=201)
def schedule_inspection(body: InspectionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project_access(db, user, body.project_id, "inspections.manage")
    if body.assigned_to:
        m = db.query(ProjectMember).filter(ProjectMember.project_id == body.project_id, ProjectMember.user_id == body.assigned_to).first()
        from backend.app.core.permissions import CAPABILITIES
        if not m or m.role not in CAPABILITIES["inspections.perform"]:
            raise HTTPException(422, "Choose a project member who can carry out inspections.")
    i = Inspection(project_id=body.project_id, title=body.title.strip(), work_zone=body.work_zone or None,
                   scheduled_for=to_utc(body.scheduled_for), assigned_to=body.assigned_to, created_by=user.id,
                   checklist=[{"text": t.strip()[:300], "result": None, "note": ""} for t in body.checklist if t.strip()])
    db.add(i)
    notify(db, [body.assigned_to], kind="inspection", project_id=body.project_id, title=f"Inspection scheduled: {i.title}",
           body=f"{i.scheduled_for:%d %b %Y}", exclude=user.id)
    audit(db, user, "Inspection scheduled", "Safety", body.project_id, i.title)
    db.commit()
    return _inspections(db, [i])[0]


@router.post("/inspections/{inspection_id}/complete")
def complete_inspection(inspection_id: int, body: InspectionComplete, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = db.get(Inspection, inspection_id)
    if not i:
        raise HTTPException(404, "Inspection not found.")
    project_access(db, user, i.project_id, "inspections.perform")
    if i.status != "scheduled":
        raise HTTPException(409, "This inspection has already been completed or cancelled.")
    if any(c.result is None for c in body.checklist):
        raise HTTPException(422, "Answer every item on the checklist.")
    i.checklist = [c.model_dump() for c in body.checklist]
    i.summary, i.status, i.completed_by, i.completed_at = body.summary.strip() or None, "completed", user.id, utcnow()
    audit(db, user, "Inspection completed", "Safety", i.project_id, i.title)
    db.commit()
    return _inspections(db, [i])[0]


@router.post("/inspections/{inspection_id}/cancel")
def cancel_inspection(inspection_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    i = db.get(Inspection, inspection_id)
    if not i:
        raise HTTPException(404, "Inspection not found.")
    project_access(db, user, i.project_id, "inspections.manage")
    if i.status != "scheduled":
        raise HTTPException(409, "Only a scheduled inspection can be cancelled.")
    i.status = "cancelled"
    db.commit()
    return _inspections(db, [i])[0]


# --------------------------------------------------------------------------- notifications
@router.get("/notifications")
def notifications(unread: bool = False, skip: int = Query(0, ge=0), limit: int = Query(30, ge=1, le=100),
                  db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(UserNotification).filter(UserNotification.user_id == user.id)
    count = q.filter(UserNotification.read_at.is_(None)).count()
    if unread:
        q = q.filter(UserNotification.read_at.is_(None))
    rows = q.order_by(UserNotification.id.desc()).offset(skip).limit(limit).all()
    return {"unread": count, "items": [{"id": n.id, "kind": n.kind, "severity": n.severity, "title": n.title, "body": n.body,
                                        "project_id": n.project_id, "violation_id": n.violation_id, "read": bool(n.read_at),
                                        "created_at": n.created_at} for n in rows]}


class ReadIn(BaseModel):
    ids: list[int] | None = None  # None = all


@router.post("/notifications/read")
def mark_read(body: ReadIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(UserNotification).filter(UserNotification.user_id == user.id, UserNotification.read_at.is_(None))
    if body.ids is not None:
        q = q.filter(UserNotification.id.in_(body.ids))
    q.update({"read_at": utcnow()}, synchronize_session=False)
    db.commit()
    return {"ok": True}


# --------------------------------------------------------------------------- statistics
def statistics(db: Session, user: User, project_id: int | None, start: datetime, end: datetime) -> dict:
    """Every figure is a count of stored records the user may see. False positives are reported separately."""
    rows = filtered(db, user, project_id).filter(Violation.created_at >= start, Violation.created_at < end).all()
    real = [v for v in rows if v.status != "false_positive"]
    first_day, last_day = local(start).date(), local(end - timedelta(seconds=1)).date()
    weekly = (last_day - first_day).days >= 45
    buckets: dict[date, Counter] = {}
    d = first_day - timedelta(days=first_day.weekday()) if weekly else first_day
    while d <= last_day:
        buckets[d] = Counter()
        d += timedelta(days=7 if weekly else 1)
    for v in real:
        day = local(v.created_at).date()
        buckets.setdefault(day - timedelta(days=day.weekday()) if weekly else day, Counter())[v.severity] += 1
    closed = [v for v in real if v.status in ("resolved", "closed") and v.resolved_at]
    with_due = [v for v in closed if v.due_date]
    hours = sorted((v.resolved_at - v.created_at).total_seconds() / 3600 for v in closed)
    reviewed_ai = [v for v in rows if v.source != "manual" and v.status not in ("needs_review", "needs_inspection")]

    def group(key, names):
        table = defaultdict(lambda: {"total": 0, "open": 0, "resolved": 0, "overdue": 0})
        for v in real:
            k = getattr(v, key)
            if k is None:
                continue
            t = table[k]
            t["total"] += 1
            t["open"] += v.status in UNRESOLVED
            t["resolved"] += v.status in ("resolved", "closed")
            t["overdue"] += is_overdue(v)
        return sorted(({"id": k, "name": names.get(k, str(k)), **t} for k, t in table.items()), key=lambda r: -r["total"])

    names = dict(db.query(User.id, User.full_name).filter(User.id.in_({v.assigned_to for v in real if v.assigned_to})).all())
    cams = dict(db.query(SiteCamera.id, SiteCamera.name).filter(SiteCamera.id.in_({v.camera_id for v in real if v.camera_id})).all())
    projects = dict(db.query(Project.id, Project.name).filter(Project.id.in_({v.project_id for v in real})).all())
    contractor_ids = {(m.project_id, m.user_id) for m in db.query(ProjectMember).filter(
        ProjectMember.role == "contractor", ProjectMember.project_id.in_({v.project_id for v in real})).all()}
    by_person = group("assigned_to", names)
    contractors = {u for _, u in contractor_ids}
    return {
        "from": first_day, "to": last_day, "interval": "week" if weekly else "day",
        "total": len(real), "false_positives": len(rows) - len(real),
        "open": sum(v.status in UNRESOLVED for v in real), "overdue": sum(is_overdue(v) for v in real),
        "resolved": sum(v.status in ("resolved", "closed") for v in real),
        "by_status": dict(Counter(v.status for v in rows)), "by_severity": {s: sum(v.severity == s for v in real) for s in SEVERITIES},
        "by_category": [{"id": c, "name": CATALOG[c]["label"], "total": n} for c, n in Counter(v.category for v in real).most_common()],
        "by_source": dict(Counter(v.source for v in real)),
        "trend": [{"date": k, "total": sum(c.values()), **{s: c[s] for s in SEVERITIES}} for k, c in sorted(buckets.items())],
        "by_camera": group("camera_id", cams), "by_project": group("project_id", projects), "by_assignee": by_person,
        "by_contractor": [r for r in by_person if r["id"] in contractors],
        "corrective": {"resolved": len(closed), "median_hours_to_resolve": round(hours[len(hours) // 2], 1) if hours else None,
                       "with_due_date": len(with_due), "on_time": sum(v.resolved_at <= v.due_date for v in with_due)},
        "ai_review": {"reviewed": len(reviewed_ai), "confirmed": sum(v.status != "false_positive" for v in reviewed_ai)},
    }


def _range(date_from: date | None, date_to: date | None) -> tuple[datetime, datetime]:
    end_day = date_to or today()
    start_day = date_from or end_day - timedelta(days=29)
    if start_day > end_day or (end_day - start_day).days > 1100:
        raise HTTPException(422, "Choose a date range of up to three years.")
    return day_start(start_day), day_start(end_day + timedelta(days=1))


@router.get("/dashboard")
def dashboard(project_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if project_id is not None:
        project_access(db, user, project_id)
    members = [m for m in memberships(db, user) if project_id is None or m.project_id == project_id]
    ids = [m.project_id for m in members]
    start, end = _range(None, None)
    open_rows = filtered(db, user, project_id, status="open").all()
    cam_ids = [m.project_id for m in members if m.role != "contractor"]
    cams = db.query(SiteCamera).filter(SiteCamera.project_id.in_(cam_ids), SiteCamera.removed_at.is_(None)).all()
    visible = visible_violations(db, user, project_id).with_entities(Violation.id)
    events = (db.query(ViolationEvent, Violation).join(Violation, Violation.id == ViolationEvent.violation_id)
              .filter(Violation.id.in_(visible)).order_by(ViolationEvent.id.desc()).limit(12).all())
    now = utcnow()
    inspections = (db.query(Inspection).filter(Inspection.project_id.in_(ids), Inspection.status == "scheduled")
                   .order_by(Inspection.scheduled_for).limit(6).all())
    awaiting = filtered(db, user, project_id, status="resolved").count()
    urgent = sorted(open_rows, key=lambda v: (-is_overdue(v), -SEVERITIES.index(v.severity), v.created_at))[:8]
    names = dict(db.query(Project.id, Project.name).filter(Project.id.in_(ids)).all())
    return {
        "projects": len(ids), "active_projects": db.query(Project).filter(Project.id.in_(ids), Project.status == "active").count(),
        "open": len(open_rows), "open_by_severity": {s: sum(v.severity == s for v in open_rows) for s in SEVERITIES},
        "needs_review": sum(v.status == "needs_review" for v in open_rows), "needs_inspection": sum(v.status == "needs_inspection" for v in open_rows),
        "unassigned": sum(v.status == "confirmed" for v in open_rows), "overdue": sum(is_overdue(v) for v in open_rows),
        "awaiting_verification": awaiting, "mine": sum(v.assigned_to == user.id and v.status == "assigned" for v in open_rows),
        "cameras": {"total": len(cams), "online": sum(effective_status(c) == "online" for c in cams),
                    "offline": sum(effective_status(c) in ("offline", "error") for c in cams),
                    "untested": sum(c.status == "untested" for c in cams)},
        "urgent": [summary(v) | {"project_name": names.get(v.project_id)} for v in urgent],
        "inspections": _inspections(db, inspections),
        "activity": [{"id": e.id, "violation_id": v.id, "label": CATALOG[v.category]["label"], "project_name": names.get(v.project_id),
                      "actor": e.actor_name, "action": e.action, "to": e.to_status, "at": e.created_at} for e, v in events],
        "last_30_days": statistics(db, user, project_id, start, end), "generated_at": now,
    }


# --------------------------------------------------------------------------- reports
def _report_scope(db, user, project_id):
    if project_id is not None:
        return [project_access(db, user, project_id, "reports.view").project]
    ids = accessible_project_ids(db, user, "reports.view")
    if not ids:
        raise HTTPException(403, "Your role does not include reports.")
    return db.query(Project).filter(Project.id.in_(ids)).all()


@router.get("/reports/summary")
def report_summary(project_id: int | None = None, date_from: date | None = None, date_to: date | None = None,
                   db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    scope = _report_scope(db, user, project_id)
    start, end = _range(date_from, date_to)
    insp = db.query(Inspection).filter(Inspection.project_id.in_([p.id for p in scope]), Inspection.status != "cancelled", or_(
        and_(Inspection.scheduled_for >= start, Inspection.scheduled_for < end),
        and_(Inspection.completed_at >= start, Inspection.completed_at < end))).all()
    done = [i for i in insp if i.status == "completed"]
    items = Counter(c.get("result") for i in done for c in i.checklist)
    return statistics(db, user, project_id, start, end) | {"inspections": {
        "scheduled": len(insp), "completed": len(done), "items_passed": items["pass"], "items_failed": items["fail"]}}


def _safe_cell(value) -> str:
    """Spreadsheets run cells that start with these characters as formulas."""
    s = "" if value is None else str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


@router.get("/reports/violations.csv")
def report_csv(project_id: int | None = None, date_from: date | None = None, date_to: date | None = None, status: str | None = None,
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    _report_scope(db, user, project_id)
    start, end = _range(date_from, date_to)
    rows = filtered(db, user, project_id, status=status).filter(Violation.created_at >= start, Violation.created_at < end).order_by(Violation.id).all()
    names = dict(db.query(User.id, User.full_name).filter(User.id.in_({x for v in rows for x in (v.assigned_to, v.reviewed_by, v.verified_by) if x})).all())
    projects = dict(db.query(Project.id, Project.name).filter(Project.id.in_({v.project_id for v in rows})).all())
    cams = dict(db.query(SiteCamera.id, SiteCamera.name).filter(SiteCamera.id.in_({v.camera_id for v in rows if v.camera_id})).all())
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["ID", "Project", "Category", "Severity", "Status", "Source", "Camera", "Work zone", "First seen", "Last seen",
                "AI confidence", "Description", "Reviewed by", "Responsible", "Corrective action", "Due date", "Resolved", "Resolution", "Verified by", "Time zone"])
    fmt = lambda d: local(d).strftime("%Y-%m-%d %H:%M") if d else ""  # noqa: E731
    for v in rows:
        w.writerow([_safe_cell(c) for c in (v.id, projects.get(v.project_id), CATALOG[v.category]["label"], v.severity, v.status, v.source,
                    cams.get(v.camera_id), v.work_zone, fmt(v.first_seen_at), fmt(v.last_seen_at), v.confidence, v.description,
                    names.get(v.reviewed_by), names.get(v.assigned_to), v.corrective_action, fmt(v.due_date), fmt(v.resolved_at),
                    v.resolution_notes, names.get(v.verified_by), zone_name())])
    return Response("﻿" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="violations-{local(start):%Y%m%d}-{local(end - timedelta(seconds=1)):%Y%m%d}.csv"'})


@router.get("/reports/safety.pdf")
def report_pdf(project_id: int | None = None, date_from: date | None = None, date_to: date | None = None,
               db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from backend.app.services.pdf_report import safety_report
    scope = _report_scope(db, user, project_id)
    start, end = _range(date_from, date_to)
    stats = report_summary(project_id, date_from, date_to, db, user)
    rows = (filtered(db, user, project_id).filter(Violation.created_at >= start, Violation.created_at < end, Violation.status != "false_positive")
            .order_by(Violation.id.desc()).limit(200).all())
    title = scope[0].name if project_id is not None else f"All projects ({len(scope)})"
    pdf = safety_report(title, stats, rows, user.full_name)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="safety-report-{local(start):%Y%m%d}-{local(end - timedelta(seconds=1)):%Y%m%d}.pdf"'})


@router.get("/reports/uploads/{job_id}.pdf")
def upload_pdf(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from backend.app.api.media import _job
    from backend.app.services.pdf_report import media_report
    job = _job(db, user, job_id)
    if job.status != "done":
        raise HTTPException(409, "The analysis has not finished yet.")
    rows = visible_violations(db, user).filter(Violation.job_id == job.id).order_by(Violation.id).all()
    return Response(media_report(job, db.get(Project, job.project_id).name, rows), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="analysis-{job.id[:8]}.pdf"'})


@router.get("/reports/review-feedback")
def review_feedback(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Reviewer verdicts on AI findings, for the next training round (see AI_MODEL_DOCUMENTATION.md)."""
    project_access(db, user, project_id, "project.edit")
    rows = (db.query(Violation).filter(Violation.project_id == project_id, Violation.source != "manual", Violation.reviewed_at.isnot(None),
                                       Violation.evidence_key.isnot(None)).order_by(Violation.id).all())
    return [{"id": v.id, "category": v.category, "verdict": "false_positive" if v.status == "false_positive" else "confirmed",
             "score": v.confidence, "model_version": v.model_version, "bbox": v.boxes[0]["bbox"] if v.boxes else None,
             "image": summary(v)["evidence_url"]} for v in rows if v.status != "needs_inspection"]
