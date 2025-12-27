from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

class AlertResponse(BaseModel):
    id: int
    company_id: int
    agent_type: str
    alert_type: str
    severity: str
    title: str
    message: str
    recommendation: Optional[str]
    score: Optional[float]
    confidence: Optional[float]
    reasons: List[str]
    evidence: Dict[str, Any]
    money_impact: float
    is_read: int
    is_resolved: int
    generated_at: datetime
    
    class Config:
        from_attributes = True
