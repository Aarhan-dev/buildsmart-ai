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
