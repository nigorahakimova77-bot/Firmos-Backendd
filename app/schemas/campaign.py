from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CampaignCreate(BaseModel):
    name: str
    channel: str
    spend: float = 0
    revenue: float = 0
    clicks: int = 0
    conversions: int = 0
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CampaignResponse(BaseModel):
    id: int
    company_id: int
    name: str
    channel: str
    spend: float
    revenue: float
    clicks: int
    conversions: int
    cac: Optional[float]
    real_roi: Optional[float]
    status: str
    start_date: Optional[datetime]
    end_date: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True
