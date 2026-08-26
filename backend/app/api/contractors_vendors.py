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
