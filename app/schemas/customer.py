from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CustomerResponse(BaseModel):
    id: int
    company_id: int
    name: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    total_orders: int
    completed_orders: int
    cancelled_orders: int
    total_revenue: float
    total_cost: float
    avg_profit_per_order: float
    loss_amount: float
    cancel_rate: float
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True
