from typing import List, Optional, Union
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
def list_materials(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(Material)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((Material.project_id == num_pid) | (Material.project_id == clean_pid))
        except Exception:
            q = q.filter(Material.project_id == clean_pid)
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
def list_transactions(project_id: Optional[Union[int, str]] = None, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    q = db.query(InventoryTransaction)
    if project_id and str(project_id) not in ("undefined", "null", "all"):
        clean_pid = str(project_id).strip()
        try:
            num_pid = int(clean_pid.replace("proj_", ""))
            q = q.filter((InventoryTransaction.project_id == num_pid) | (InventoryTransaction.project_id == clean_pid))
        except Exception:
            q = q.filter(InventoryTransaction.project_id == clean_pid)
    return q.order_by(InventoryTransaction.id.desc()).all()
