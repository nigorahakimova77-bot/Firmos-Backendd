from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class OrderCreate(BaseModel):
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    order_amount: float
    prepayment_amount: float = 0
    order_source: str = "website"
    cost: float = 0
    ip_address: Optional[str] = None

class OrderResponse(BaseModel):
    id: int
    company_id: int
    customer_id: Optional[int]
    order_amount: float
    prepayment_amount: float
    order_source: str
    status: str
    cost: float
    revenue: float
    risk_score: Optional[int]
    risk_level: Optional[str]
    risk_reasons: Optional[str]
    order_time: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True

class OrderRiskResponse(BaseModel):
    order_id: int
    risk_score: int
    risk_level: str
    reasons: List[str]
    recommendation: str
    generated_at: datetime
