import json
from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Task, Milestone
from backend.app.schemas.schemas import TaskCreate, TaskUpdate, TaskResponse, MilestoneCreate, MilestoneResponse

router = APIRouter(prefix="/tasks", tags=["Tasks & Milestones"])

@router.get("", response_model=List[TaskResponse])
def list_tasks(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Task)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Task.project_id == num_pid) | (Task.project_id == clean_pid))
        except Exception:
            q = q.filter(Task.project_id == clean_pid)
    return q.all()

@router.post("", response_model=TaskResponse)
def create_task(task_in: TaskCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    task = Task(**task_in.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_up: TaskUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    for k, v in task_up.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    return task

@router.delete("/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return {"message": "Task deleted"}

# Milestones
@router.get("/milestones", response_model=List[MilestoneResponse])
def list_milestones(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Milestone)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Milestone.project_id == num_pid) | (Milestone.project_id == clean_pid))
        except Exception:
            q = q.filter(Milestone.project_id == clean_pid)
    return q.order_by(Milestone.order_index).all()

@router.post("/milestones", response_model=MilestoneResponse)
def create_milestone(m_in: MilestoneCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    m = Milestone(**m_in.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m
