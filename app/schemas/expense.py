from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ExpenseCreate(BaseModel):
    category: str
    vendor: Optional[str] = None
    description: Optional[str] = None
    amount: float
    linked_revenue: float = 0
    expense_date: Optional[datetime] = None

class ExpenseResponse(BaseModel):
    id: int
    company_id: int
    category: str
    vendor: Optional[str]
    description: Optional[str]
    amount: float
    linked_revenue: float
    impact_ratio: Optional[float]
    status: str
    expense_date: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True
