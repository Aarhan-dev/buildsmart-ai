from typing import List, Optional, Union
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.core.database import get_db
from backend.app.core.security import get_current_user
from backend.app.models.models import Expense, Project
from backend.app.schemas.schemas import ExpenseCreate, ExpenseResponse

router = APIRouter(prefix="/finance", tags=["Finance & Expenses"])

@router.get("/expenses", response_model=List[ExpenseResponse])
def list_expenses(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Expense)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Expense.project_id == num_pid) | (Expense.project_id == clean_pid))
        except Exception:
            q = q.filter(Expense.project_id == clean_pid)
    return q.order_by(Expense.date.desc()).all()

@router.post("/expenses", response_model=ExpenseResponse)
def create_expense(exp_in: ExpenseCreate, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    exp_dict = exp_in.model_dump()
    exp = Expense(**exp_dict)
    
    # Update project spent
    try:
        pid = exp.project_id
        project = db.query(Project).filter((Project.id == pid) | (str(Project.id) == str(pid))).first()
        if project:
            project.spent += exp.amount
    except Exception:
        pass
        
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp

@router.get("/summary")
def get_finance_summary(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    proj_q = db.query(Project)
    exp_q = db.query(Expense)
    
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            proj_q = proj_q.filter((Project.id == num_pid) | (Project.id == clean_pid))
            exp_q = exp_q.filter((Expense.project_id == num_pid) | (Expense.project_id == clean_pid))
        except Exception:
            proj_q = proj_q.filter(Project.id == clean_pid)
            exp_q = exp_q.filter(Expense.project_id == clean_pid)
        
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
