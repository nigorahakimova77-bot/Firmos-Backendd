from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, Expense
from app.schemas.expense import ExpenseCreate, ExpenseResponse
from app.utils.auth import get_current_user
from app.services.cashflow_agent import CashflowAgentService

router = APIRouter(prefix="/expenses", tags=["expenses"])

@router.post("/", response_model=ExpenseResponse)
async def create_expense(
    expense_data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    expense = Expense(
        company_id=current_user.company_id,
        category=expense_data.category,
        vendor=expense_data.vendor,
        description=expense_data.description,
        amount=expense_data.amount,
        linked_revenue=expense_data.linked_revenue,
        expense_date=expense_data.expense_date or datetime.utcnow()
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    
    cashflow_service = CashflowAgentService(db, current_user.company_id)
    cashflow_service.analyze_expense_weight()
    
    return expense

@router.get("/", response_model=List[ExpenseResponse])
async def get_expenses(
    skip: int = 0,
    limit: int = 100,
    category: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Expense).filter(Expense.company_id == current_user.company_id)
    
    if category:
        query = query.filter(Expense.category == category)
    
    expenses = query.order_by(Expense.expense_date.desc()).offset(skip).limit(limit).all()
    
    return expenses

@router.get("/{expense_id}", response_model=ExpenseResponse)
async def get_expense(
    expense_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.company_id == current_user.company_id
    ).first()
    
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    return expense

@router.delete("/{expense_id}")
async def delete_expense(
    expense_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    expense = db.query(Expense).filter(
        Expense.id == expense_id,
        Expense.company_id == current_user.company_id
    ).first()
    
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    db.delete(expense)
    db.commit()
    
    return {"message": "Expense deleted"}

@router.get("/categories/list")
async def get_expense_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    expenses = db.query(Expense.category).filter(
        Expense.company_id == current_user.company_id
    ).distinct().all()
    
    return {"categories": [e[0] for e in expenses]}
