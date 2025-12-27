from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, ComplianceItem
from app.schemas.compliance import ComplianceItemCreate, ComplianceItemResponse
from app.utils.auth import get_current_user
from app.services.compliance_agent import ComplianceAgentService

router = APIRouter(prefix="/compliance", tags=["compliance"])

@router.post("/", response_model=ComplianceItemResponse)
async def create_compliance_item(
    item_data: ComplianceItemCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = ComplianceItem(
        company_id=current_user.company_id,
        item_type=item_data.item_type,
        title=item_data.title,
        description=item_data.description,
        law_reference=item_data.law_reference,
        deadline=item_data.deadline,
        potential_fine=item_data.potential_fine
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    
    compliance_service = ComplianceAgentService(db, current_user.company_id)
    compliance_service.calculate_legal_risk()
    
    return item

@router.get("/", response_model=List[ComplianceItemResponse])
async def get_compliance_items(
    skip: int = 0,
    limit: int = 100,
    item_type: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(ComplianceItem).filter(ComplianceItem.company_id == current_user.company_id)
    
    if item_type:
        query = query.filter(ComplianceItem.item_type == item_type)
    
    items = query.order_by(ComplianceItem.deadline).offset(skip).limit(limit).all()
    
    return items

@router.get("/{item_id}", response_model=ComplianceItemResponse)
async def get_compliance_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(ComplianceItem).filter(
        ComplianceItem.id == item_id,
        ComplianceItem.company_id == current_user.company_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    return item

@router.put("/{item_id}/status")
async def update_compliance_status(
    item_id: int,
    status: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(ComplianceItem).filter(
        ComplianceItem.id == item_id,
        ComplianceItem.company_id == current_user.company_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    valid_statuses = ["PENDING", "IN_PROGRESS", "COMPLETED", "OVERDUE"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    item.status = status
    db.commit()
    
    return {"message": "Status updated", "status": status}

@router.delete("/{item_id}")
async def delete_compliance_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = db.query(ComplianceItem).filter(
        ComplianceItem.id == item_id,
        ComplianceItem.company_id == current_user.company_id
    ).first()
    
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    db.delete(item)
    db.commit()
    
    return {"message": "Item deleted"}

@router.get("/deadlines/upcoming")
async def get_upcoming_deadlines(
    days: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    compliance_service = ComplianceAgentService(db, current_user.company_id)
    deadlines = compliance_service.get_upcoming_deadlines(days)
    
    return {"deadlines": deadlines}
