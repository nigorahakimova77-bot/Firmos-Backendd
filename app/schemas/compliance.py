from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ComplianceItemCreate(BaseModel):
    item_type: str
    title: str
    description: Optional[str] = None
    law_reference: Optional[str] = None
    deadline: Optional[datetime] = None
    potential_fine: float = 0

class ComplianceItemResponse(BaseModel):
    id: int
    company_id: int
    item_type: str
    title: str
    description: Optional[str]
    law_reference: Optional[str]
    deadline: Optional[datetime]
    risk_level: str
    potential_fine: float
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True
