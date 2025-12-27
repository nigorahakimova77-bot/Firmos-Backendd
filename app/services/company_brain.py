from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.models import Alert, Metric, Company, Order, Expense
from app.services.sales_agent import SalesAgentService
from app.services.cashflow_agent import CashflowAgentService
from app.services.tax_agent import TaxAgentService
from app.services.marketing_agent import MarketingAgentService
from app.services.compliance_agent import ComplianceAgentService
from app.services.cybersecurity_agent import CybersecurityAgentService

class CompanyBrainService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
        
        self.sales = SalesAgentService(db, company_id)
        self.cashflow = CashflowAgentService(db, company_id)
        self.tax = TaxAgentService(db, company_id)
        self.marketing = MarketingAgentService(db, company_id)
        self.compliance = ComplianceAgentService(db, company_id)
        self.cybersecurity = CybersecurityAgentService(db, company_id)
    
    def calculate_priority(self) -> List[Dict[str, Any]]:
        alerts = self.db.query(Alert).filter(
            Alert.company_id == self.company_id,
            Alert.is_resolved == 0
        ).order_by(Alert.generated_at.desc()).all()
        
        priorities = []
        for alert in alerts:
            risk_weight = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}.get(alert.severity, 1)
            money_weight = min(3, alert.money_impact / 1000000) if alert.money_impact else 0
            
            deadline_weight = 0
            if alert.agent_type == "compliance":
                deadline_weight = 2
            
            priority_score = risk_weight * 30 + money_weight * 40 + deadline_weight * 30
            
            priorities.append({
                "alert_id": alert.id,
                "agent_type": alert.agent_type,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "money_impact": alert.money_impact,
                "priority_score": priority_score,
                "recommendation": alert.recommendation
            })
        
        priorities.sort(key=lambda x: x["priority_score"], reverse=True)
        
        self._save_metric("priorities", priorities[:10])
        return priorities
    
    def detect_conflicts(self) -> List[Dict[str, Any]]:
        conflicts = []
        
        marketing_data = self.marketing.get_dashboard_data()
        compliance_data = self.compliance.get_dashboard_data()
        
        if marketing_data.get("total_roi", 0) > 50 and compliance_data.get("legal_risk_score", 100) < 50:
            conflicts.append({
                "type": "MARKETING_VS_COMPLIANCE",
                "agent1": "marketing",
                "agent1_says": "Reklama byudjetini oshiring",
                "agent2": "compliance",
                "agent2_says": "Yuridik xavf yuqori",
                "resolution": "Avval yuridik masalalarni hal qiling, keyin marketing"
            })
        
        cashflow_data = self.cashflow.get_dashboard_data()
        if cashflow_data.get("runway_days", 999) < 60:
            if marketing_data.get("total_roi", 0) > 0:
                conflicts.append({
                    "type": "CASHFLOW_VS_MARKETING",
                    "agent1": "cashflow",
                    "agent1_says": "Xarajatlarni kamaytiring",
                    "agent2": "marketing",
                    "agent2_says": "Marketing ROI ijobiy",
                    "resolution": "Faqat eng foydali kampaniyalarni davom ettiring"
                })
        
        self._save_metric("conflicts", conflicts)
        return conflicts
    
    def generate_decision_paths(self, issue_type: str) -> List[Dict[str, Any]]:
        paths = {
            "cashflow_crisis": [
                {
                    "option": "A",
                    "title": "Xarajatlarni keskin kamaytirish",
                    "cost": 0,
                    "risk": "Xodimlar ketishi mumkin",
                    "runway_impact": "+30 kun",
                    "revenue_impact": "-20%"
                },
                {
                    "option": "B",
                    "title": "Investitsiya jalb qilish",
                    "cost": "Ulush berish",
                    "risk": "Vaqt talab qiladi",
                    "runway_impact": "+90 kun",
                    "revenue_impact": "0%"
                },
                {
                    "option": "C",
                    "title": "Kredit olish",
                    "cost": "Foiz to'lash",
                    "risk": "Qarz yuklamasi",
                    "runway_impact": "+60 kun",
                    "revenue_impact": "-5%"
                }
            ],
            "security_breach": [
                {
                    "option": "A",
                    "title": "Hozir tuzatish",
                    "cost": 2000000,
                    "risk": "Yo'q",
                    "time": "1-2 kun"
                },
                {
                    "option": "B",
                    "title": "Kechiktirish",
                    "cost": 0,
                    "risk": "Jarima va obro' yo'qotish",
                    "time": "Noma'lum"
                }
            ],
            "tax_issue": [
                {
                    "option": "A",
                    "title": "Hujjatlarni to'g'rilash",
                    "cost": 500000,
                    "risk": "Past",
                    "savings": "15% soliq tejash"
                },
                {
                    "option": "B",
                    "title": "Hozirgicha davom etish",
                    "cost": 0,
                    "risk": "Tekshiruv xavfi",
                    "savings": "0%"
                }
            ]
        }
        
        return paths.get(issue_type, [])
    
    def simulate_30_60_90(self) -> Dict[str, Any]:
        cashflow = self.cashflow.calculate_runway()
        runway = cashflow.get("value", 999)
        burn_rate = cashflow.get("burn_rate", 0)
        
        current_balance = self.company.current_balance or 0
        
        day_30 = current_balance - (burn_rate / 30 * 30)
        day_60 = current_balance - (burn_rate / 30 * 60)
        day_90 = current_balance - (burn_rate / 30 * 90)
        
        simulation = {
            "30_days": {
                "balance": max(0, day_30),
                "status": "STABLE" if day_30 > burn_rate else "WARNING" if day_30 > 0 else "CRITICAL"
            },
            "60_days": {
                "balance": max(0, day_60),
                "status": "STABLE" if day_60 > burn_rate * 2 else "WARNING" if day_60 > 0 else "CRITICAL"
            },
            "90_days": {
                "balance": max(0, day_90),
                "status": "STABLE" if day_90 > burn_rate * 3 else "WARNING" if day_90 > 0 else "CRITICAL"
            }
        }
        
        self._save_metric("simulation_30_60_90", simulation)
        return simulation
    
    def get_one_screen_summary(self) -> Dict[str, Any]:
        priorities = self.calculate_priority()
        
        today_actions = []
        for p in priorities[:3]:
            if p["recommendation"]:
                today_actions.append(p["recommendation"])
            else:
                today_actions.append(p["title"])
        
        return {
            "top_issue": priorities[0] if priorities else None,
            "today_actions": today_actions,
            "conflicts": self.detect_conflicts()[:2]
        }
    
    def get_investor_mode(self) -> Dict[str, Any]:
        cashflow = self.cashflow.calculate_runway()
        security = self.cybersecurity.calculate_security_risk_score()
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        
        last_month_orders = [o for o in orders if o.created_at and o.created_at >= datetime.utcnow() - timedelta(days=30)]
        prev_month_orders = [o for o in orders if o.created_at and datetime.utcnow() - timedelta(days=60) <= o.created_at < datetime.utcnow() - timedelta(days=30)]
        
        last_revenue = sum(o.revenue or o.order_amount for o in last_month_orders)
        prev_revenue = sum(o.revenue or o.order_amount for o in prev_month_orders)
        
        growth = ((last_revenue - prev_revenue) / prev_revenue * 100) if prev_revenue > 0 else 0
        
        return {
            "runway_days": cashflow.get("value", 0),
            "risk_level": security.get("risk_level", "MEDIUM"),
            "growth_percent": growth,
            "total_revenue": total_revenue,
            "burn_rate": cashflow.get("burn_rate", 0),
            "key_metrics": {
                "MRR": last_revenue,
                "Churn": 5,
                "CAC": 50000,
                "LTV": 500000
            }
        }
    
    def get_evidence_chain(self, alert_id: int) -> Dict[str, Any]:
        alert = self.db.query(Alert).filter(Alert.id == alert_id).first()
        
        if not alert:
            return {"error": "Alert not found"}
        
        return {
            "alert_id": alert.id,
            "title": alert.title,
            "agent": alert.agent_type,
            "evidence": alert.evidence,
            "reasons": alert.reasons,
            "calculation": f"Score calculated based on: {', '.join(alert.reasons) if alert.reasons else 'N/A'}",
            "recommendation": alert.recommendation,
            "generated_at": alert.generated_at.isoformat() if alert.generated_at else None
        }
    
    def compare_with_history(self) -> Dict[str, Any]:
        current_alerts = self.db.query(Alert).filter(
            Alert.company_id == self.company_id,
            Alert.generated_at >= datetime.utcnow() - timedelta(days=7)
        ).count()
        
        previous_alerts = self.db.query(Alert).filter(
            Alert.company_id == self.company_id,
            Alert.generated_at >= datetime.utcnow() - timedelta(days=14),
            Alert.generated_at < datetime.utcnow() - timedelta(days=7)
        ).count()
        
        change = ((current_alerts - previous_alerts) / previous_alerts * 100) if previous_alerts > 0 else 0
        
        return {
            "current_week_alerts": current_alerts,
            "previous_week_alerts": previous_alerts,
            "change_percent": change,
            "trend": "UP" if change > 0 else "DOWN" if change < 0 else "STABLE",
            "message": f"O'tgan haftaga nisbatan xavf {abs(change):.0f}% {'oshdi' if change > 0 else 'kamaydi'}"
        }
    
    def generate_daily_message(self) -> Dict[str, Any]:
        priorities = self.calculate_priority()
        summary = self.get_one_screen_summary()
        
        critical_count = len([p for p in priorities if p["severity"] == "HIGH"])
        
        if critical_count > 0:
            message = f"DIQQAT: Bugun {critical_count} ta muhim qaror talab qilinadi."
        elif priorities:
            message = f"Bugun {len(priorities)} ta masala e'tiboringizni kutmoqda."
        else:
            message = "Bugun barcha ko'rsatkichlar barqaror."
        
        return {
            "date": datetime.utcnow().date().isoformat(),
            "message": message,
            "critical_count": critical_count,
            "total_issues": len(priorities),
            "top_action": summary["today_actions"][0] if summary["today_actions"] else None
        }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        sales_data = self.sales.get_dashboard_data()
        cashflow_data = self.cashflow.get_dashboard_data()
        
        priorities = self.calculate_priority()
        conflicts = self.detect_conflicts()
        simulation = self.simulate_30_60_90()
        daily = self.generate_daily_message()
        
        overall_score = 100
        critical_alerts = len([p for p in priorities if p["severity"] == "HIGH"])
        overall_score -= critical_alerts * 15
        
        if cashflow_data.get("runway_days", 999) < 30:
            overall_score -= 30
        elif cashflow_data.get("runway_days", 999) < 60:
            overall_score -= 15
        
        overall_score = max(0, overall_score)
        
        if overall_score >= 70:
            overall_status = "SAFE"
        elif overall_score >= 40:
            overall_status = "WARNING"
        else:
            overall_status = "CRITICAL"
        
        agents = [
            {
                "agent_type": "sales",
                "name": "Savdo Agenti",
                "status": "WARNING" if sales_data.get("risky_orders_count", 0) > 5 else "SAFE",
                "main_message": f"{sales_data.get('risky_orders_count', 0)} ta xavfli zakaz",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "sales"])
            },
            {
                "agent_type": "cashflow",
                "name": "Pul Oqimi",
                "status": "CRITICAL" if cashflow_data.get("runway_days", 999) < 30 else "WARNING" if cashflow_data.get("runway_days", 999) < 60 else "SAFE",
                "main_message": f"Runway: {cashflow_data.get('runway_days', 0)} kun",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "cashflow"])
            },
            {
                "agent_type": "tax",
                "name": "Soliq",
                "status": "SAFE",
                "main_message": "Soliq holati",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "tax"])
            },
            {
                "agent_type": "marketing",
                "name": "Marketing",
                "status": "SAFE",
                "main_message": "Marketing holati",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "marketing"])
            },
            {
                "agent_type": "compliance",
                "name": "Yuridik",
                "status": "SAFE",
                "main_message": "Yuridik holat",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "compliance"])
            },
            {
                "agent_type": "cybersecurity",
                "name": "Xavfsizlik",
                "status": "SAFE",
                "main_message": "Xavfsizlik holati",
                "alerts_count": len([p for p in priorities if p["agent_type"] == "cybersecurity"])
            }
        ]
        
        return {
            "overall_status": overall_status,
            "overall_score": overall_score,
            "today_profit": sales_data.get("today_profit", 0),
            "today_loss": 0,
            "runway_days": cashflow_data.get("runway_days"),
            "top_issues": [
                {
                    "title": p["title"],
                    "agent_type": p["agent_type"],
                    "severity": p["severity"],
                    "money_impact": p["money_impact"],
                    "recommendation": p["recommendation"]
                }
                for p in priorities[:3]
            ],
            "today_actions": [p["title"] for p in priorities[:3]],
            "agents": agents,
            "conflicts": conflicts,
            "simulation": simulation,
            "daily_message": daily["message"],
            "last_updated": datetime.utcnow()
        }
    
    def _save_metric(self, metric_name: str, value: Any):
        metric = Metric(
            company_id=self.company_id,
            metric_type="company_brain",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
