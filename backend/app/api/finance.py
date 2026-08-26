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
