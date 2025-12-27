from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.utils.auth import get_current_user
from app.services.sales_agent import SalesAgentService
from app.services.cashflow_agent import CashflowAgentService
from app.services.tax_agent import TaxAgentService
from app.services.marketing_agent import MarketingAgentService
from app.services.compliance_agent import ComplianceAgentService
from app.services.cybersecurity_agent import CybersecurityAgentService
from app.services.company_brain import CompanyBrainService

router = APIRouter(prefix="/agents", tags=["agents"])

@router.get("/sales/dashboard")
async def get_sales_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/sales/loss-customers")
async def get_loss_customers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return {"loss_customers": service.analyze_loss_customers()}

@router.get("/sales/channels")
async def get_sales_channels(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return {"channels": service.analyze_sales_channels()}

@router.get("/sales/fraud-detection")
async def detect_fraud(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return {"fraud_alerts": service.detect_fraud_orders()}

@router.get("/sales/funnel")
async def get_funnel(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return {"funnel": service.analyze_funnel()}

@router.get("/sales/daily-report")
async def get_sales_daily_report(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = SalesAgentService(db, current_user.company_id)
    return service.generate_daily_report()

@router.get("/cashflow/dashboard")
async def get_cashflow_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CashflowAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/cashflow/runway")
async def get_runway(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CashflowAgentService(db, current_user.company_id)
    return service.calculate_runway()

@router.get("/cashflow/leaks")
async def get_leaks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CashflowAgentService(db, current_user.company_id)
    return {"leaks": service.detect_leaks()}

@router.post("/cashflow/simulate")
async def simulate_decision(
    expense_id: int,
    period_days: int = 60,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CashflowAgentService(db, current_user.company_id)
    return service.simulate_decision(expense_id, period_days)

@router.get("/cashflow/causal-map")
async def get_causal_map(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CashflowAgentService(db, current_user.company_id)
    return {"causal_map": service.analyze_causal_map()}

@router.get("/tax/dashboard")
async def get_tax_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = TaxAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/tax/risk")
async def get_tax_risk(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = TaxAgentService(db, current_user.company_id)
    return service.analyze_tax_risk()

@router.get("/tax/overpayment")
async def get_overpayment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = TaxAgentService(db, current_user.company_id)
    return service.detect_overpayment()

@router.get("/tax/optimization")
async def get_tax_optimization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = TaxAgentService(db, current_user.company_id)
    return {"optimizations": service.find_optimization()}

@router.get("/tax/explain/{article}")
async def explain_tax_law(
    article: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = TaxAgentService(db, current_user.company_id)
    return service.explain_law(article)

@router.get("/marketing/dashboard")
async def get_marketing_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = MarketingAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/marketing/roi")
async def get_roi(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = MarketingAgentService(db, current_user.company_id)
    return {"roi_data": service.calculate_real_roi()}

@router.get("/marketing/cac")
async def get_cac(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = MarketingAgentService(db, current_user.company_id)
    return service.analyze_cac()

@router.get("/marketing/budget-recommendations")
async def get_budget_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = MarketingAgentService(db, current_user.company_id)
    return {"recommendations": service.recommend_budget()}

@router.get("/compliance/dashboard")
async def get_compliance_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = ComplianceAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/compliance/risk")
async def get_legal_risk(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = ComplianceAgentService(db, current_user.company_id)
    return service.calculate_legal_risk()

@router.get("/compliance/regulation-changes")
async def get_regulation_changes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = ComplianceAgentService(db, current_user.company_id)
    return {"changes": service.check_regulation_changes()}

@router.get("/cybersecurity/dashboard")
async def get_cybersecurity_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CybersecurityAgentService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/cybersecurity/risk-score")
async def get_security_risk_score(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CybersecurityAgentService(db, current_user.company_id)
    return service.calculate_security_risk_score()

@router.get("/cybersecurity/recurring-threats")
async def get_recurring_threats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CybersecurityAgentService(db, current_user.company_id)
    return {"threats": service.get_recurring_threats()}

@router.get("/company-brain/dashboard")
async def get_company_brain_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/company-brain/priorities")
async def get_priorities(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return {"priorities": service.calculate_priority()}

@router.get("/company-brain/conflicts")
async def get_conflicts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return {"conflicts": service.detect_conflicts()}

@router.get("/company-brain/decision-paths/{issue_type}")
async def get_decision_paths(
    issue_type: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return {"paths": service.generate_decision_paths(issue_type)}

@router.get("/company-brain/simulation")
async def get_simulation(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.simulate_30_60_90()

@router.get("/company-brain/investor-mode")
async def get_investor_mode(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.get_investor_mode()

@router.get("/company-brain/evidence/{alert_id}")
async def get_evidence_chain(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.get_evidence_chain(alert_id)

@router.get("/company-brain/history-comparison")
async def get_history_comparison(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.compare_with_history()
