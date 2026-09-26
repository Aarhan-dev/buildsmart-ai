from typing import List, Optional, Union
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Worker, Attendance
from backend.app.schemas.schemas import WorkerCreate, WorkerUpdate, WorkerResponse, AttendanceCreate, AttendanceResponse

router = APIRouter(prefix="/workers", tags=["Workforce & Attendance"])

@router.get("", response_model=List[WorkerResponse])
def list_workers(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Worker)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Worker.project_id == num_pid) | (Worker.project_id == clean_pid))
        except Exception:
            q = q.filter(Worker.project_id == clean_pid)
    return q.all()

@router.post("", response_model=WorkerResponse)
def create_worker(w_in: WorkerCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    w = Worker(**w_in.model_dump())
    if not w.photo:
        w.photo = f"https://api.dicebear.com/7.x/avataaars/svg?seed={w.name}"
    db.add(w)
    db.commit()
    db.refresh(w)
    return w

@router.put("/{worker_id}", response_model=WorkerResponse)
def update_worker(worker_id: int, w_up: WorkerUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    w = db.query(Worker).filter(Worker.id == worker_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Worker not found")
    for k, v in w_up.model_dump(exclude_unset=True).items():
        setattr(w, k, v)
    db.commit()
    db.refresh(w)
    return w

@router.delete("/{worker_id}")
def delete_worker(worker_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    w = db.query(Worker).filter(Worker.id == worker_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Worker not found")
    db.delete(w)
    db.commit()
    return {"message": "Worker removed"}

@router.post("/{worker_id}/toggle-presence")
def toggle_presence(worker_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    w = db.query(Worker).filter(Worker.id == worker_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Worker not found")
    w.is_currently_on_site = not w.is_currently_on_site
    db.commit()
    db.refresh(w)
    return {"worker_id": w.id, "name": w.name, "is_currently_on_site": w.is_currently_on_site}

@router.get("/attendance", response_model=List[AttendanceResponse])
def list_attendance(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Attendance)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Attendance.project_id == num_pid) | (Attendance.project_id == clean_pid))
        except Exception:
            q = q.filter(Attendance.project_id == clean_pid)
    return q.order_by(Attendance.id.desc()).all()
