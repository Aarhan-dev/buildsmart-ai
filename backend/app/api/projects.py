from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_roles
from backend.app.models.models import Project, Task, Worker, Material, Expense, Incident, DailyReport
from backend.app.schemas.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["Projects"])

def ensure_skyvista_project(db: Session):
    try:
        existing = db.query(Project).filter(
            (Project.project_code == "SVH-PUN-001") | (Project.name == "SkyVista Heights")
        ).first()
        if not existing:
            svh = Project(
                project_code="SVH-PUN-001",
                name="SkyVista Heights",
                client="SkyVista Heights",
                location="Baner, Pune",
                project_type="Residential",
                status="active",
                start_date="2026-09-01",
                expected_end_date="2029-08-31",
                budget=850000000.0,
                spent=0.0,
                planned_progress=15.0,
                actual_progress=12.0,
                description="SkyVista Heights - Luxury High-Rise Residential Development, Baner, Pune",
                cover_image="https://images.unsplash.com/photo-1545324418-cc1a3fa10c00?w=800&auto=format&fit=crop&q=80"
            )
            db.add(svh)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"[DB Warning] Could not ensure SkyVista project: {e}")

@router.get("", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    ensure_skyvista_project(db)
    return db.query(Project).all()

@router.post("", response_model=ProjectResponse)
def create_project(project_in: ProjectCreate, db: Session = Depends(get_db), current_user = Depends(require_roles(["builder", "pm", "admin", "site_engineer"]))):
    existing = db.query(Project).filter(Project.project_code == project_in.project_code).first()
    if existing:
        return existing
    
    project = Project(**project_in.model_dump())
    if not project.manager_id:
        project.manager_id = current_user.id
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: int, project_update: ProjectUpdate, db: Session = Depends(get_db), current_user = Depends(require_roles(["builder", "pm", "admin"]))):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    for k, v in project_update.model_dump(exclude_unset=True).items():
        setattr(project, k, v)
        
    db.commit()
    db.refresh(project)
    return project

@router.delete("/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db), current_user = Depends(require_roles(["builder", "admin"]))):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    db.delete(project)
    db.commit()
    return {"message": "Project deleted successfully"}

@router.get("/{project_id}/summary")
def get_project_summary(project_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    tasks_count = db.query(Task).filter(Task.project_id == project_id).count()
    completed_tasks = db.query(Task).filter(Task.project_id == project_id, Task.status == "completed").count()
    workers_on_site = db.query(Worker).filter(Worker.project_id == project_id, Worker.is_currently_on_site == True).count()
    open_incidents = db.query(Incident).filter(Incident.project_id == project_id, Incident.status != "resolved").count()
    
    return {
        "project": project,
        "tasks_total": tasks_count,
        "tasks_completed": completed_tasks,
        "workers_on_site": workers_on_site,
        "open_incidents": open_incidents,
        "remaining_budget": project.budget - project.spent,
        "progress_gap": round(project.planned_progress - project.actual_progress, 1)
    }
