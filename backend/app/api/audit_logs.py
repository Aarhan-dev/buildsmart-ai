"""Activity log. Managers see their projects' entries, everyone sees their own."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.api.documents_reports import resolve
from backend.app.core.clock import day_start, to_utc, today
from backend.app.core.database import get_db
from backend.app.core.permissions import accessible_project_ids
from backend.app.core.security import get_current_user
from backend.app.models.models import AuditLog, User
from backend.app.schemas.schemas import AuditLogResponse, AuditLogStats

router = APIRouter(prefix="/audit-logs", tags=["Audit trail"])


class AuditIn(BaseModel):
    """Workspace changes (units, sales, finance) reported by the app for the signed-in user."""
    action: str = Field(min_length=1, max_length=100)
    module: str = Field("General", max_length=100)
    project_id: int | str | None = None
    entity_type: str | None = Field(None, max_length=100)
    entity_id: str | int | None = None
    description: str = Field("", max_length=4000)
    old_value: str | None = Field(None, max_length=4000)
    new_value: str | None = Field(None, max_length=4000)
    status: str = Field("success", max_length=50)
    details: str | None = Field(None, max_length=8000)


def _query(db: Session, user: User, project_id: str | None):
    q = db.query(AuditLog)
    if project_id and project_id not in ("undefined", "null", "all"):
        a = resolve(db, user, project_id)
        q = q.filter(AuditLog.project_id == a.project.id)
        return q if a.can("audit.view") else q.filter(AuditLog.user_id == user.id)
    return q.filter(or_(AuditLog.user_id == user.id, AuditLog.project_id.in_(accessible_project_ids(db, user, "audit.view"))))


@router.get("", response_model=list[AuditLogResponse])
def get_audit_logs(project_id: str | None = None, module: str | None = None, action: str | None = None, status: str | None = None,
                   search: str | None = Query(None, max_length=100), start_date: datetime | None = None, end_date: datetime | None = None,
                   skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = _query(db, user, project_id)
    if module and module.lower() != "all":
        q = q.filter(AuditLog.module == module)
    if action and action.lower() != "all":
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    if status and status.lower() != "all":
        q = q.filter(AuditLog.status == status)
    if start_date:
        q = q.filter(AuditLog.created_at >= to_utc(start_date))
    if end_date:
        q = q.filter(AuditLog.created_at <= to_utc(end_date))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(*(c.ilike(term) for c in (AuditLog.action, AuditLog.description, AuditLog.user_name, AuditLog.entity_type, AuditLog.module))))
    return q.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/stats", response_model=AuditLogStats)
def get_audit_stats(project_id: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = _query(db, user, project_id)
    failed = AuditLog.status == "failed"
    return AuditLogStats(
        total_activities=q.count(), failed_actions=q.filter(failed).count(),
        today_activities=q.filter(AuditLog.created_at >= day_start(today())).count(),
        critical_actions=q.filter(or_(AuditLog.action.ilike("%delete%"), AuditLog.action.ilike("%removed%"), AuditLog.action.ilike("%budget%"), failed)).count())


@router.post("", response_model=AuditLogResponse, status_code=201)
def create_audit_log(body: AuditIn, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pid = None
    if body.project_id is not None:
        try:
            pid = resolve(db, user, str(body.project_id)).project.id
        except HTTPException:
            pid = None  # a workspace project that is not linked yet: keep the entry on the user
    log = AuditLog(user_id=user.id, user_name=user.full_name, action=body.action.strip(), module=body.module.strip(), project_id=pid,
                   entity_type=(body.entity_type or body.module).strip(), entity_id=None if body.entity_id is None else str(body.entity_id)[:100],
                   description=body.description.strip(), old_value=body.old_value, new_value=body.new_value, status=body.status,
                   ip_address=request.client.host if request.client else None, details=body.details or "{}")
    db.add(log)
    db.commit()
    return log
