from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

class SecurityEventCreate(BaseModel):
    event_type: str
    title: str
    description: Optional[str] = None
    ip_address: Optional[str] = None
    endpoint: Optional[str] = None
    requests_per_min: int = 0
    unique_ips: int = 0
    data_size_mb: float = 0

class SecurityEventResponse(BaseModel):
    id: int
    company_id: int
    event_type: str
    severity: str
    title: str
    description: Optional[str]
    ip_address: Optional[str]
    endpoint: Optional[str]
    requests_per_min: int
    unique_ips: int
    data_size_mb: float
    confidence: float
    money_impact: float
    evidence: Dict[str, Any]
    is_resolved: int
    event_time: datetime
    created_at: datetime
    
    class Config:
        from_attributes = True
