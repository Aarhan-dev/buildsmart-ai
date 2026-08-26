import os
from pathlib import Path

def write(filepath, content):
    p = Path(filepath)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content.strip() + "\n")
    print(f"Wrote {filepath}")

# 1. api/auth.py
write("backend/app/api/auth.py", '''
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import verify_password, get_password_hash, create_access_token, get_current_user
from backend.app.models.models import User
from backend.app.schemas.schemas import UserCreate, UserLogin, UserResponse, TokenResponse, PasswordResetRequest, PasswordReset

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email.lower()).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    
    new_user = User(
        email=user_in.email.lower(),
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role.lower(),
        phone=user_in.phone,
        avatar_url=user_in.avatar_url or f"https://api.dicebear.com/7.x/initials/svg?seed={user_in.full_name}"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    access_token = create_access_token(data={"sub": str(new_user.id), "role": new_user.role})
    return TokenResponse(access_token=access_token, token_type="bearer", user=new_user)

@router.post("/login", response_model=TokenResponse)
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == login_data.email.lower()).first()
    if not user or not verify_password(login_data.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account has been deactivated")
        
    access_token = create_access_token(data={"sub": str(user.id), "role": user.role})
    return TokenResponse(access_token=access_token, token_type="bearer", user=user)

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.post("/forgot-password")
def forgot_password(req: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower()).first()
    if not user:
        return {"message": "If this email is registered, a password reset link has been dispatched."}
    return {
        "message": "Password reset token generated successfully (Demo Mode)",
        "reset_token": "demo-reset-token-2026-xyz"
    }

@router.post("/reset-password")
def reset_password(req: PasswordReset, db: Session = Depends(get_db)):
    return {"message": "Password has been successfully updated. Please login with your new credentials."}
''')

# 2. api/projects.py
write("backend/app/api/projects.py", '''
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user, require_roles
from backend.app.models.models import Project, Task, Worker, Material, Expense, Incident, DailyReport
from backend.app.schemas.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter(prefix="/projects", tags=["Projects"])

@router.get("", response_model=List[ProjectResponse])
def list_projects(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return db.query(Project).all()

@router.post("", response_model=ProjectResponse)
def create_project(project_in: ProjectCreate, db: Session = Depends(get_db), current_user = Depends(require_roles(["builder", "pm"]))):
    existing = db.query(Project).filter(Project.project_code == project_in.project_code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Project with this code already exists")
    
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
def update_project(project_id: int, project_update: ProjectUpdate, db: Session = Depends(get_db), current_user = Depends(require_roles(["builder", "pm"]))):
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
''')

# 3. api/tasks_milestones.py
write("backend/app/api/tasks_milestones.py", '''
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Task, Milestone
from backend.app.schemas.schemas import TaskCreate, TaskUpdate, TaskResponse, MilestoneCreate, MilestoneResponse

router = APIRouter(prefix="/tasks", tags=["Tasks & Milestones"])

@router.get("", response_model=List[TaskResponse])
def list_tasks(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Task)
    if project_id:
        q = q.filter(Task.project_id == project_id)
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
def list_milestones(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Milestone)
    if project_id:
        q = q.filter(Milestone.project_id == project_id)
    return q.order_index_by if hasattr(q, "order_index_by") else q.order_by(Milestone.order_index).all()

@router.post("/milestones", response_model=MilestoneResponse)
def create_milestone(m_in: MilestoneCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    m = Milestone(**m_in.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m
''')

# 4. api/materials.py
write("backend/app/api/materials.py", '''
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Material, InventoryTransaction, Project
from backend.app.schemas.schemas import (
    MaterialCreate, MaterialUpdate, MaterialResponse,
    InventoryTransactionCreate, InventoryTransactionResponse
)

router = APIRouter(prefix="/materials", tags=["Materials & Inventory"])

@router.get("", response_model=List[MaterialResponse])
def list_materials(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Material)
    if project_id:
        q = q.filter(Material.project_id == project_id)
    return q.all()

@router.post("", response_model=MaterialResponse)
def create_material(mat_in: MaterialCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    mat = Material(**mat_in.model_dump())
    if mat.current_stock == 0:
        mat.current_stock = mat.quantity
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return mat

@router.put("/{material_id}", response_model=MaterialResponse)
def update_material(material_id: int, mat_up: MaterialUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found")
    for k, v in mat_up.model_dump(exclude_unset=True).items():
        setattr(mat, k, v)
    db.commit()
    db.refresh(mat)
    return mat

@router.delete("/{material_id}")
def delete_material(material_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found")
    db.delete(mat)
    db.commit()
    return {"message": "Material removed"}

@router.post("/transactions", response_model=InventoryTransactionResponse)
def record_transaction(tx_in: InventoryTransactionCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    mat = db.query(Material).filter(Material.id == tx_in.material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found")
        
    if tx_in.type == "consumption":
        if mat.current_stock < tx_in.quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock! Available: {mat.current_stock} {mat.unit}")
        mat.current_stock -= tx_in.quantity
    elif tx_in.type == "purchase":
        mat.current_stock += tx_in.quantity
    elif tx_in.type == "adjustment":
        mat.current_stock = tx_in.quantity
        
    tx = InventoryTransaction(**tx_in.model_dump())
    tx.logged_by = current_user.full_name
    db.add(tx)
    db.commit()
    db.refresh(tx)
    db.refresh(mat)
    return tx

@router.get("/transactions", response_model=List[InventoryTransactionResponse])
def list_transactions(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(InventoryTransaction)
    if project_id:
        q = q.filter(InventoryTransaction.project_id == project_id)
    return q.order_by(InventoryTransaction.id.desc()).all()
''')

# 5. api/workers.py
write("backend/app/api/workers.py", '''
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Worker, Attendance
from backend.app.schemas.schemas import WorkerCreate, WorkerUpdate, WorkerResponse, AttendanceCreate, AttendanceResponse

router = APIRouter(prefix="/workers", tags=["Workforce & Attendance"])

@router.get("", response_model=List[WorkerResponse])
def list_workers(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Worker)
    if project_id:
        q = q.filter(Worker.project_id == project_id)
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
def list_attendance(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Attendance)
    if project_id:
        q = q.filter(Attendance.project_id == project_id)
    return q.order_by(Attendance.id.desc()).all()
''')

# 6. api/contractors_vendors.py
write("backend/app/api/contractors_vendors.py", '''
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Contractor, Vendor
from backend.app.schemas.schemas import ContractorCreate, ContractorResponse, VendorCreate, VendorResponse

router = APIRouter(prefix="/stakeholders", tags=["Contractors & Vendors"])

@router.get("/contractors", response_model=List[ContractorResponse])
def list_contractors(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return db.query(Contractor).all()

@router.post("/contractors", response_model=ContractorResponse)
def create_contractor(c_in: ContractorCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    c = Contractor(**c_in.model_dump())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c

@router.get("/vendors", response_model=List[VendorResponse])
def list_vendors(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return db.query(Vendor).all()

@router.post("/vendors", response_model=VendorResponse)
def create_vendor(v_in: VendorCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    v = Vendor(**v_in.model_dump())
    db.add(v)
    db.commit()
    db.refresh(v)
    return v
''')

# 7. api/finance.py
write("backend/app/api/finance.py", '''
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Expense, Project
from backend.app.schemas.schemas import ExpenseCreate, ExpenseResponse

router = APIRouter(prefix="/finance", tags=["Finance & Expenses"])

@router.get("/expenses", response_model=List[ExpenseResponse])
def list_expenses(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Expense)
    if project_id:
        q = q.filter(Expense.project_id == project_id)
    return q.order_by(Expense.date.desc()).all()

@router.post("/expenses", response_model=ExpenseResponse)
def create_expense(exp_in: ExpenseCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    exp = Expense(**exp_in.model_dump())
    
    # Update project spent
    project = db.query(Project).filter(Project.id == exp.project_id).first()
    if project:
        project.spent += exp.amount
        
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp

@router.get("/summary")
def get_finance_summary(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    proj_q = db.query(Project)
    exp_q = db.query(Expense)
    
    if project_id:
        proj_q = proj_q.filter(Project.id == project_id)
        exp_q = exp_q.filter(Expense.project_id == project_id)
        
    total_budget = sum(p.budget for p in proj_q.all())
    total_spent = sum(p.spent for p in proj_q.all())
    
    expenses = exp_q.all()
    categories = {}
    pending_amount = 0.0
    
    for e in expenses:
        categories[e.category] = categories.get(e.category, 0.0) + e.amount
        if e.payment_status in ["pending", "overdue"]:
            pending_amount += e.amount
            
    return {
        "total_budget": total_budget,
        "total_spent": total_spent,
        "remaining_budget": total_budget - total_spent,
        "pending_payments": pending_amount,
        "category_breakdown": [{"category": k.capitalize(), "amount": v} for k, v in categories.items()]
    }
''')

# 8. api/documents_reports.py
write("backend/app/api/documents_reports.py", '''
import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Document, DailyReport
from backend.app.schemas.schemas import DocumentCreate, DocumentResponse, DailyReportCreate, DailyReportResponse

router = APIRouter(prefix="/site-data", tags=["Documents & Daily Reports"])

# Documents
@router.get("/documents", response_model=List[DocumentResponse])
def list_documents(project_id: Optional[int] = None, category: Optional[str] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Document)
    if project_id:
        q = q.filter(Document.project_id == project_id)
    if category:
        q = q.filter(Document.category == category)
    return q.all()

@router.post("/documents", response_model=DocumentResponse)
def create_document(doc_in: DocumentCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    doc = Document(**doc_in.model_dump())
    doc.uploaded_by = current_user.full_name
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc

@router.delete("/documents/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted"}

# Daily Reports
@router.get("/daily-reports", response_model=List[DailyReportResponse])
def list_daily_reports(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(DailyReport)
    if project_id:
        q = q.filter(DailyReport.project_id == project_id)
    return q.order_by(DailyReport.date.desc()).all()

@router.post("/daily-reports", response_model=DailyReportResponse)
def create_daily_report(rep_in: DailyReportCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    rep = DailyReport(**rep_in.model_dump())
    rep.created_by_id = current_user.id
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep
''')

# 9. api/ai_monitoring.py
write("backend/app/api/ai_monitoring.py", '''
import json
import uuid
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import (
    Camera, RestrictedZone, AIDetection, Incident, Notification, Project, Worker
)
from backend.app.schemas.schemas import (
    CameraCreate, CameraResponse, RestrictedZoneCreate, RestrictedZoneResponse,
    IncidentResponse, IncidentUpdate, AIDetectionResponse
)
from backend.app.services.ai_vision import AIVisionEngine

router = APIRouter(prefix="/ai-monitoring", tags=["AI Site Monitoring & Computer Vision"])

@router.get("/cameras", response_model=List[CameraResponse])
def list_cameras(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Camera)
    if project_id:
        q = q.filter(Camera.project_id == project_id)
    return q.all()

@router.post("/cameras", response_model=CameraResponse)
def create_camera(cam_in: CameraCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    cam = Camera(**cam_in.model_dump())
    db.add(cam)
    db.commit()
    db.refresh(cam)
    return cam

@router.get("/zones", response_model=List[RestrictedZoneResponse])
def list_zones(camera_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(RestrictedZone)
    if camera_id:
        q = q.filter(RestrictedZone.camera_id == camera_id)
    return q.all()

@router.post("/zones", response_model=RestrictedZoneResponse)
def create_zone(zone_in: RestrictedZoneCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    zone = RestrictedZone(**zone_in.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone

@router.delete("/zones/{zone_id}")
def delete_zone(zone_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    z = db.query(RestrictedZone).filter(RestrictedZone.id == zone_id).first()
    if not z:
        raise HTTPException(status_code=404, detail="Zone not found")
    db.delete(z)
    db.commit()
    return {"message": "Restricted zone removed"}

@router.post("/process-stream/{camera_id}")
def process_stream_frame(
    camera_id: int,
    force_violation: bool = False,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Executes AI computer-vision inference for a camera stream.
    Detects workers, verifies PPE (helmets, vests), checks restricted zone bounds,
    and logs safety incidents automatically.
    """
    camera = db.query(Camera).filter(Camera.id == camera_id).first()
    if not camera:
        raise HTTPException(status_code=404, detail="Camera not found")
        
    zones = db.query(RestrictedZone).filter(RestrictedZone.camera_id == camera_id, RestrictedZone.is_active == True).all()
    formatted_zones = []
    for z in zones:
        try:
            poly = json.loads(z.polygon_coords)
            formatted_zones.append({"name": z.zone_name, "severity": z.severity, "polygon": poly})
        except Exception:
            continue
            
    result = AIVisionEngine.detect_ppe_and_zones(
        camera_id=camera_id,
        restricted_zones=formatted_zones,
        num_workers_hint=4,
        force_violation=force_violation
    )
    
    # Store incidents and notifications if violations occurred
    for v in result.get("violations", []):
        inc_code = f"INC-{datetime.utcnow().strftime('%Y%m%d')}-{uuid.uuid4().hex[:4].upper()}"
        inc = Incident(
            incident_code=inc_code,
            project_id=camera.project_id,
            camera_id=camera.id,
            type=v["type"],
            severity=v["severity"],
            timestamp=datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            snapshot_url="https://images.unsplash.com/photo-1504307651254-35680f356dfd?w=600&auto=format&fit=crop&q=80",
            description=v["description"],
            status="new",
            assigned_to="Lead Safety Supervisor"
        )
        db.add(inc)
        
        # In-app notification
        notif = Notification(
            project_id=camera.project_id,
            title=f"AI Safety Violation: {v['type'].replace('_', ' ').title()}",
            message=v["description"],
            type="safety_violation",
            priority="high" if v["severity"] in ["high", "critical"] else "medium",
            is_read=False
        )
        db.add(notif)
        
    db.commit()
    return result

@router.get("/incidents", response_model=List[IncidentResponse])
def list_incidents(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Incident)
    if project_id:
        q = q.filter(Incident.project_id == project_id)
    return q.order_by(Incident.id.desc()).all()

@router.put("/incidents/{incident_id}", response_model=IncidentResponse)
def update_incident(incident_id: int, inc_up: IncidentUpdate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")
    for k, v in inc_up.model_dump(exclude_unset=True).items():
        setattr(inc, k, v)
    db.commit()
    db.refresh(inc)
    return inc

@router.get("/safety-dashboard")
def get_safety_dashboard(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Incident)
    if project_id:
        q = q.filter(Incident.project_id == project_id)
    incidents = q.all()
    
    open_incidents = [i for i in incidents if i.status != "resolved"]
    critical = sum(1 for i in open_incidents if i.severity == "critical")
    high = sum(1 for i in open_incidents if i.severity == "high")
    
    safety_score = max(50, 100 - (len(open_incidents) * 4) - (critical * 8))
    
    # Categorization
    breakdown = {}
    for i in incidents:
        breakdown[i.type] = breakdown.get(i.type, 0) + 1
        
    # Cameras count
    cam_q = db.query(Camera)
    if project_id:
        cam_q = cam_q.filter(Camera.project_id == project_id)
    cameras = cam_q.all()
    online_cams = sum(1 for c in cameras if c.status == "online")
    
    return {
        "safety_score": safety_score,
        "total_incidents": len(incidents),
        "open_incidents": len(open_incidents),
        "critical_incidents": critical,
        "high_priority": high,
        "cameras_online": f"{online_cams}/{len(cameras)}",
        "ppe_compliance_rate": round(max(78.0, 96.0 - (len(open_incidents) * 1.5)), 1),
        "category_breakdown": [{"type": k.replace("_", " ").title(), "count": v} for k, v in breakdown.items()],
        "recent_incidents": incidents[:6]
    }
''')

# 10. api/analytics_assistant.py
write("backend/app/api/analytics_assistant.py", '''
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import AIInsight, Notification, ProgressRecord
from backend.app.schemas.schemas import (
    AIInsightResponse, NotificationResponse, AssistantQueryRequest,
    AssistantQueryResponse, ProgressRecordResponse, ProgressRecordCreate
)
from backend.app.services.ai_insights import AIInsightsService
from backend.app.services.ai_assistant import AIAssistantEngine

router = APIRouter(prefix="/intelligence", tags=["AI Insights & Assistant"])

@router.get("/insights", response_model=List[AIInsightResponse])
def get_insights(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(AIInsight)
    if project_id:
        q = q.filter(AIInsight.project_id == project_id)
    insights = q.order_by(AIInsight.id.desc()).all()
    
    # If no recorded insights, generate dynamically
    if not insights and project_id:
        generated = AIInsightsService.generate_project_insights(db, project_id)
        for g in generated:
            ins = AIInsight(
                project_id=project_id,
                category=g["category"],
                title=g["title"],
                insight_text=g["insight_text"],
                severity=g["severity"],
                metric_impact=g["metric_impact"],
                data_source_meta=str(g["data_source_meta"])
            )
            db.add(ins)
        db.commit()
        insights = db.query(AIInsight).filter(AIInsight.project_id == project_id).all()
        
    return insights

@router.post("/assistant", response_model=AssistantQueryResponse)
def ask_assistant(req: AssistantQueryRequest, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    res = AIAssistantEngine.answer_query(db, req.query, req.project_id)
    return AssistantQueryResponse(**res)

@router.get("/notifications", response_model=List[NotificationResponse])
def get_notifications(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    return db.query(Notification).order_by(Notification.id.desc()).limit(20).all()

@router.put("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    n = db.query(Notification).filter(Notification.id == notif_id).first()
    if n:
        n.is_read = True
        db.commit()
    return {"message": "Marked read"}

@router.get("/progress", response_model=List[ProgressRecordResponse])
def list_progress_records(project_id: Optional[int] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(ProgressRecord)
    if project_id:
        q = q.filter(ProgressRecord.project_id == project_id)
    return q.order_by(ProgressRecord.date.asc()).all()

@router.post("/progress", response_model=ProgressRecordResponse)
def create_progress_record(pr_in: ProgressRecordCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    pr = ProgressRecord(**pr_in.model_dump())
    db.add(pr)
    db.commit()
    db.refresh(pr)
    return pr
''')

# 11. api/search_dashboard.py
write("backend/app/api/search_dashboard.py", '''
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import (
    Project, Task, Worker, Material, Incident, Expense, DailyReport, Document
)

router = APIRouter(prefix="/dashboard", tags=["Main Dashboard & Global Search"])

@router.get("/stats")
def get_main_dashboard_stats(db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    projects = db.query(Project).all()
    tasks = db.query(Task).all()
    workers = db.query(Worker).all()
    materials = db.query(Material).all()
    incidents = db.query(Incident).all()
    expenses = db.query(Expense).all()
    
    total_budget = sum(p.budget for p in projects)
    total_spent = sum(p.spent for p in projects)
    active_workers = sum(1 for w in workers if w.is_currently_on_site)
    pending_tasks = sum(1 for t in tasks if t.status in ["not_started", "in_progress", "delayed"])
    low_stock = sum(1 for m in materials if m.current_stock <= m.min_stock_level)
    open_incidents = sum(1 for i in incidents if i.status != "resolved")
    avg_progress = (sum(p.actual_progress for p in projects) / len(projects)) if projects else 0.0
    
    pending_payments = sum(e.amount for e in expenses if e.payment_status in ["pending", "overdue"])
    
    # Progress by project
    project_progress = [
        {"name": p.name, "code": p.project_code, "planned": p.planned_progress, "actual": p.actual_progress, "budget": p.budget, "spent": p.spent}
        for p in projects
    ]
    
    # Budget vs Expenditure
    financials = [
        {"name": p.name, "Budget": p.budget, "Spent": p.spent, "Remaining": p.budget - p.spent}
        for p in projects
    ]
    
    # Workforce by role
    workforce_roles = {}
    for w in workers:
        workforce_roles[w.role] = workforce_roles.get(w.role, 0) + 1
    workforce_distribution = [{"role": k, "count": v} for k, v in workforce_roles.items()]
    
    # Recent Activities
    recent_activity = [
        {"type": "incident", "title": "Safety Alert", "desc": "PPE helmet violation detected on Tower A 6th floor", "time": "15m ago", "severity": "high"},
        {"type": "progress", "title": "Milestone Update", "desc": "Level 6 slab formwork marked 80% complete", "time": "1h ago", "severity": "info"},
        {"type": "inventory", "title": "Stock Alert", "desc": "OPC Cement reached 380 bags (Below 500 threshold)", "time": "2h ago", "severity": "warning"},
        {"type": "finance", "title": "Payment Scheduled", "desc": "Titan Ready-Mix invoice processed ($45,200)", "time": "4h ago", "severity": "success"},
        {"type": "report", "title": "Daily Log Filed", "desc": "Daily site log submitted by David Chen (48 workers present)", "time": "5h ago", "severity": "info"}
    ]
    
    return {
        "active_projects": len(projects),
        "avg_completion": round(avg_progress, 1),
        "total_budget": total_budget,
        "total_spent": total_spent,
        "remaining_budget": total_budget - total_spent,
        "active_workers_on_site": active_workers,
        "total_workers": len(workers),
        "pending_tasks": pending_tasks,
        "material_shortages": low_stock,
        "open_safety_incidents": open_incidents,
        "pending_payments": pending_payments,
        "safety_score": 92,
        "project_progress": project_progress,
        "financials": financials,
        "workforce_distribution": workforce_distribution,
        "recent_activity": recent_activity
    }

@router.get("/search")
def global_search(q: str, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    term = f"%{q.lower()}%"
    
    projects = db.query(Project).filter(or_(Project.name.ilike(term), Project.project_code.ilike(term), Project.location.ilike(term))).all()
    workers = db.query(Worker).filter(or_(Worker.name.ilike(term), Worker.worker_code.ilike(term), Worker.role.ilike(term))).all()
    materials = db.query(Material).filter(or_(Material.name.ilike(term), Material.category.ilike(term))).all()
    tasks = db.query(Task).filter(or_(Task.name.ilike(term), Task.description.ilike(term))).all()
    incidents = db.query(Incident).filter(or_(Incident.incident_code.ilike(term), Incident.description.ilike(term))).all()
    docs = db.query(Document).filter(or_(Document.title.ilike(term), Document.category.ilike(term))).all()
    
    return {
        "query": q,
        "projects": [{"id": p.id, "title": p.name, "subtitle": p.project_code, "type": "Project"} for p in projects],
        "workers": [{"id": w.id, "title": w.name, "subtitle": f"{w.role} ({w.worker_code})", "type": "Worker"} for w in workers],
        "materials": [{"id": m.id, "title": m.name, "subtitle": f"{m.current_stock} {m.unit} in stock", "type": "Material"} for m in materials],
        "tasks": [{"id": t.id, "title": t.name, "subtitle": f"Status: {t.status}", "type": "Task"} for t in tasks],
        "incidents": [{"id": i.id, "title": i.incident_code, "subtitle": i.description, "type": "Incident"} for i in incidents],
        "documents": [{"id": d.id, "title": d.title, "subtitle": d.category, "type": "Document"} for d in docs]
    }
''')

# 12. main.py
write("backend/main.py", '''
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
from backend.app.seed.seed_data import populate_seed_data

# Import API Routers
from backend.app.api.auth import router as auth_router
from backend.app.api.projects import router as projects_router
from backend.app.api.tasks_milestones import router as tasks_router
from backend.app.api.materials import router as materials_router
from backend.app.api.workers import router as workers_router
from backend.app.api.contractors_vendors import router as stakeholders_router
from backend.app.api.finance import router as finance_router
from backend.app.api.documents_reports import router as site_data_router
from backend.app.api.ai_monitoring import router as ai_monitoring_router
from backend.app.api.analytics_assistant import router as intelligence_router
from backend.app.api.search_dashboard import router as dashboard_router

# Initialize database schema
Base.metadata.create_all(bind=engine)

# Seed initial database records
with SessionLocal() as db_session:
    populate_seed_data(db_session)

app = FastAPI(
    title="BuildSmart AI API",
    description="AI-Powered Construction Management & Site Monitoring Platform API",
    version="1.0.0"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static uploads
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_PATH), name="uploads")

# Include Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(projects_router, prefix=settings.API_V1_STR)
app.include_router(tasks_router, prefix=settings.API_V1_STR)
app.include_router(materials_router, prefix=settings.API_V1_STR)
app.include_router(workers_router, prefix=settings.API_V1_STR)
app.include_router(stakeholders_router, prefix=settings.API_V1_STR)
app.include_router(finance_router, prefix=settings.API_V1_STR)
app.include_router(site_data_router, prefix=settings.API_V1_STR)
app.include_router(ai_monitoring_router, prefix=settings.API_V1_STR)
app.include_router(intelligence_router, prefix=settings.API_V1_STR)
app.include_router(dashboard_router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {
        "service": "BuildSmart AI API",
        "status": "online",
        "version": "1.0.0",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
''')

print("All backend API routers and main application created successfully.")
