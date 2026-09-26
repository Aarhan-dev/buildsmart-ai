from typing import List, Optional, Union
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_, func

from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import AuditLog, User
from backend.app.schemas.schemas import AuditLogCreate, AuditLogResponse, AuditLogStats

router = APIRouter(prefix="/audit-logs", tags=["Enterprise Audit Trail"])

@router.get("", response_model=List[AuditLogResponse])
def get_audit_logs(
    project_id: Optional[Union[int, str]] = None,
    module: Optional[str] = None,
    action: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AuditLog)

    if project_id is not None and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((AuditLog.project_id == num_pid) | (AuditLog.project_id == clean_pid))
        except Exception:
            q = q.filter(AuditLog.project_id == clean_pid)
    if module and module.lower() != "all":
        q = q.filter(AuditLog.module == module)
    if action and action.lower() != "all":
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    if status and status.lower() != "all":
        q = q.filter(AuditLog.status == status)
    if start_date:
        try:
            dt_start = datetime.fromisoformat(start_date)
            q = q.filter(AuditLog.created_at >= dt_start)
        except Exception:
            pass
    if end_date:
        try:
            dt_end = datetime.fromisoformat(end_date)
            q = q.filter(AuditLog.created_at <= dt_end)
        except Exception:
            pass
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                AuditLog.action.ilike(term),
                AuditLog.description.ilike(term),
                AuditLog.user_name.ilike(term),
                AuditLog.entity_type.ilike(term),
                AuditLog.module.ilike(term),
            )
        )

    return q.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/stats", response_model=AuditLogStats)
def get_audit_stats(
    project_id: Optional[Union[int, str]] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(AuditLog)
    if project_id is not None and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((AuditLog.project_id == num_pid) | (AuditLog.project_id == clean_pid))
        except Exception:
            q = q.filter(AuditLog.project_id == clean_pid)

    total_activities = q.count()

    today_start = datetime.combine(date.today(), datetime.min.time())
    today_activities = q.filter(AuditLog.created_at >= today_start).count()

    critical_actions = q.filter(
        or_(
            AuditLog.action.ilike("%delete%"),
            AuditLog.action.ilike("%budget%"),
            AuditLog.action.ilike("%violation%"),
            AuditLog.status == "failed",
        )
    ).count()

    failed_actions = q.filter(AuditLog.status == "failed").count()

    return AuditLogStats(
        total_activities=total_activities,
        today_activities=today_activities,
        critical_actions=critical_actions,
        failed_actions=failed_actions,
    )


@router.post("", response_model=AuditLogResponse, status_code=201)
def create_audit_log(
    payload: AuditLogCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client_ip = request.client.host if request.client else None
    user_display = payload.user_name or current_user.full_name or "System User"

    log_entry = AuditLog(
        user_id=current_user.id,
        user_name=user_display,
        action=payload.action.strip(),
        module=payload.module.strip(),
        project_id=payload.project_id,
        entity_type=payload.entity_type.strip(),
        entity_id=payload.entity_id,
        description=payload.description.strip(),
        old_value=payload.old_value,
        new_value=payload.new_value,
        status=payload.status,
        ip_address=client_ip,
        details=payload.details or "{}",
        created_at=datetime.utcnow(),
    )

    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)
    return log_entry
