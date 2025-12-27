from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

class AgentSummary(BaseModel):
    agent_type: str
    status: str
    score: Optional[float]
    main_message: str
    alerts_count: int
    last_updated: Optional[datetime]

class TopIssue(BaseModel):
    title: str
    agent_type: str
    severity: str
    money_impact: float
    recommendation: str

class DashboardResponse(BaseModel):
    overall_status: str
    overall_score: float
    
    today_profit: float
    today_loss: float
    runway_days: Optional[int]
    
    top_issues: List[TopIssue]
    today_actions: List[str]
    
    agents: List[AgentSummary]
    
    last_updated: datetime

class SalesAgentDashboard(BaseModel):
    today_profit: float
    risky_orders_count: int
    loss_customers_count: int
    
    orders_by_source: Dict[str, Dict[str, float]]
    recent_orders: List[Dict[str, Any]]
    
    ai_insight: str

class CashflowDashboard(BaseModel):
    runway_days: int
    today_net: float
    burn_rate: float
    
    heavy_expenses: List[Dict[str, Any]]
    leaks: List[Dict[str, Any]]
    
    cashflow_chart: List[Dict[str, Any]]
    
    ai_insight: str

class TaxDashboard(BaseModel):
    tax_risk_score: float
    overpayment_risk: float
    
    issues: List[Dict[str, Any]]
    
    ai_insight: str

class MarketingDashboard(BaseModel):
    total_roi: float
    best_campaign: Optional[str]
    
    campaigns: List[Dict[str, Any]]
    
    ai_insight: str

class ComplianceDashboard(BaseModel):
    legal_risk_score: float
    upcoming_deadlines: List[Dict[str, Any]]
    
    items: List[Dict[str, Any]]
    
    ai_insight: str

class CybersecurityDashboard(BaseModel):
    security_score: float
    critical_events: int
    
    recent_events: List[Dict[str, Any]]
    infra_health: Dict[str, Any]
    
    ai_insight: str
