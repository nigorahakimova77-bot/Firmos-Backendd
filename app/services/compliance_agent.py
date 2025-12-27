from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.models import ComplianceItem, Alert, Metric, Company

class ComplianceAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
        
        self.regulations = {
            "tax_report": {
                "name": "Soliq hisoboti",
                "frequency": "quarterly",
                "fine_base": 5000000,
                "law": "Soliq kodeksi 222-modda"
            },
            "financial_report": {
                "name": "Moliyaviy hisobot",
                "frequency": "yearly",
                "fine_base": 10000000,
                "law": "Buxgalteriya hisobi to'g'risida qonun"
            },
            "license_renewal": {
                "name": "Litsenziya yangilash",
                "frequency": "yearly",
                "fine_base": 20000000,
                "law": "Litsenziyalash to'g'risida qonun"
            },
            "employee_docs": {
                "name": "Xodimlar hujjatlari",
                "frequency": "ongoing",
                "fine_base": 3000000,
                "law": "Mehnat kodeksi"
            }
        }
    
    def calculate_legal_risk(self) -> Dict[str, Any]:
        items = self.db.query(ComplianceItem).filter(
            ComplianceItem.company_id == self.company_id
        ).all()
        
        risk_score = 100
        issues = []
        
        now = datetime.utcnow()
        for item in items:
            if item.deadline:
                days_until = (item.deadline - now).days
                
                if days_until < 0:
                    risk_score -= 30
                    item.risk_level = "HIGH"
                    issues.append({
                        "id": item.id,
                        "title": item.title,
                        "type": "OVERDUE",
                        "days_overdue": abs(days_until),
                        "potential_fine": item.potential_fine,
                        "law": item.law_reference
                    })
                elif days_until < 7:
                    risk_score -= 15
                    item.risk_level = "HIGH"
                    issues.append({
                        "id": item.id,
                        "title": item.title,
                        "type": "URGENT",
                        "days_left": days_until,
                        "potential_fine": item.potential_fine,
                        "law": item.law_reference
                    })
                elif days_until < 30:
                    risk_score -= 5
                    item.risk_level = "MEDIUM"
        
        self.db.commit()
        
        risk_score = max(0, risk_score)
        risk_level = "LOW" if risk_score >= 70 else "MEDIUM" if risk_score >= 40 else "HIGH"
        
        total_fine_risk = sum(i.get("potential_fine", 0) for i in issues)
        
        result = {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "issues_count": len(issues),
            "total_fine_risk": total_fine_risk,
            "issues": issues,
            "calculated_at": datetime.utcnow()
        }
        
        self._save_metric("legal_risk", result)
        
        if risk_level == "HIGH":
            self._create_alert(
                alert_type="LEGAL_RISK",
                severity="HIGH",
                title="Yuqori yuridik xavf",
                message=f"Jarima xavfi: {total_fine_risk:,.0f} so'm",
                score=risk_score,
                money_impact=total_fine_risk,
                evidence={"issues_count": len(issues)}
            )
        
        return result
    
    def get_upcoming_deadlines(self, days: int = 30) -> List[Dict[str, Any]]:
        now = datetime.utcnow()
        deadline_limit = now + timedelta(days=days)
        
        items = self.db.query(ComplianceItem).filter(
            ComplianceItem.company_id == self.company_id,
            ComplianceItem.deadline != None,
            ComplianceItem.deadline <= deadline_limit,
            ComplianceItem.status != "COMPLETED"
        ).order_by(ComplianceItem.deadline).all()
        
        deadlines = []
        for item in items:
            days_left = (item.deadline - now).days if item.deadline else 0
            
            deadlines.append({
                "id": item.id,
                "title": item.title,
                "type": item.item_type,
                "deadline": item.deadline.isoformat() if item.deadline else None,
                "days_left": days_left,
                "potential_fine": item.potential_fine,
                "law_reference": item.law_reference,
                "status": "OVERDUE" if days_left < 0 else "URGENT" if days_left < 7 else "UPCOMING"
            })
        
        return deadlines
    
    def check_regulation_changes(self) -> List[Dict[str, Any]]:
        changes = [
            {
                "date": "2025-01-01",
                "title": "QQS stavkasi o'zgarishi",
                "description": "2025 yildan QQS 12% dan 15% ga oshishi mumkin",
                "impact": "HIGH",
                "action_required": "Narxlarni qayta hisoblash"
            },
            {
                "date": "2025-02-01",
                "title": "Elektron hujjat aylanishi",
                "description": "Barcha hisobotlar elektron shaklda topshirilishi shart",
                "impact": "MEDIUM",
                "action_required": "ERI kalitini olish"
            }
        ]
        
        self._save_metric("regulation_changes", changes)
        return changes
    
    def analyze_contract_risks(self) -> List[Dict[str, Any]]:
        items = self.db.query(ComplianceItem).filter(
            ComplianceItem.company_id == self.company_id,
            ComplianceItem.item_type == "contract"
        ).all()
        
        risks = []
        for item in items:
            if item.deadline:
                days_left = (item.deadline - datetime.utcnow()).days
                if days_left < 30:
                    risks.append({
                        "id": item.id,
                        "title": item.title,
                        "days_until_expiry": days_left,
                        "risk_level": "HIGH" if days_left < 7 else "MEDIUM",
                        "action": "Shartnomani yangilang"
                    })
        
        return risks
    
    def generate_report(self) -> Dict[str, Any]:
        risk = self.calculate_legal_risk()
        deadlines = self.get_upcoming_deadlines()
        changes = self.check_regulation_changes()
        
        return {
            "date": datetime.utcnow().date().isoformat(),
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"],
            "total_fine_risk": risk["total_fine_risk"],
            "upcoming_deadlines": deadlines[:5],
            "regulation_changes": changes[:3],
            "ai_insight": self._generate_insight(risk, deadlines)
        }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        risk = self.calculate_legal_risk()
        deadlines = self.get_upcoming_deadlines()
        changes = self.check_regulation_changes()
        
        items = self.db.query(ComplianceItem).filter(
            ComplianceItem.company_id == self.company_id
        ).all()
        
        return {
            "legal_risk_score": risk["risk_score"],
            "upcoming_deadlines": deadlines[:5],
            "items": [
                {
                    "id": item.id,
                    "title": item.title,
                    "type": item.item_type,
                    "deadline": item.deadline.isoformat() if item.deadline else None,
                    "risk_level": item.risk_level,
                    "potential_fine": item.potential_fine,
                    "status": item.status
                }
                for item in items
            ],
            "regulation_changes": changes,
            "ai_insight": self._generate_insight(risk, deadlines)
        }
    
    def _generate_insight(self, risk: Dict, deadlines: List) -> str:
        overdue = [d for d in deadlines if d.get("status") == "OVERDUE"]
        urgent = [d for d in deadlines if d.get("status") == "URGENT"]
        
        if overdue:
            return f"DIQQAT: {len(overdue)} ta muddat o'tgan topshiriq. Jarima xavfi: {risk['total_fine_risk']:,.0f} so'm"
        elif urgent:
            return f"{len(urgent)} ta topshiriq 7 kun ichida bajarilishi kerak."
        elif risk["risk_level"] == "HIGH":
            return f"Yuridik xavf yuqori ({risk['risk_score']}/100). Tekshiruv tavsiya etiladi."
        else:
            return "Yuridik holat barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      score: float = None, money_impact: float = 0, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="compliance",
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            score=score,
            money_impact=money_impact,
            evidence=evidence or {},
            generated_at=datetime.utcnow()
        )
        self.db.add(alert)
        self.db.commit()
    
    def _save_metric(self, metric_name: str, value: Any):
        metric = Metric(
            company_id=self.company_id,
            metric_type="compliance",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
