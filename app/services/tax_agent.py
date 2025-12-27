from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.models import Expense, Order, Alert, Metric, Company

class TaxAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
        
        self.tax_rules = {
            "qqs": {
                "name": "QQS (VAT)",
                "rate": 0.12,
                "threshold": 100000000,
                "article": "243-modda"
            },
            "foyda_solig'i": {
                "name": "Foyda solig'i",
                "rate": 0.15,
                "article": "337-modda"
            },
            "ijtimoiy": {
                "name": "Ijtimoiy soliq",
                "rate": 0.12,
                "article": "403-modda"
            }
        }
    
    def analyze_tax_risk(self) -> Dict[str, Any]:
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).all()
        
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        total_expenses = sum(e.amount for e in expenses)
        
        documented_expenses = sum(e.amount for e in expenses if e.vendor)
        undocumented = total_expenses - documented_expenses
        
        risk_score = 100
        issues = []
        
        if undocumented > total_expenses * 0.2:
            risk_score -= 30
            issues.append({
                "type": "UNDOCUMENTED",
                "title": "Hujjatsiz xarajatlar",
                "description": f"{undocumented:,.0f} so'm xarajat hujjatsiz",
                "impact": undocumented * 0.15,
                "article": "Soliq kodeksi 95-modda"
            })
        
        if total_revenue > self.tax_rules["qqs"]["threshold"]:
            expected_qqs = total_revenue * self.tax_rules["qqs"]["rate"]
            issues.append({
                "type": "QQS_REQUIRED",
                "title": "QQS to'lash majburiy",
                "description": f"Aylanma {total_revenue:,.0f} so'm - QQS kerak",
                "impact": expected_qqs,
                "article": self.tax_rules["qqs"]["article"]
            })
            risk_score -= 20
        
        profit = total_revenue - total_expenses
        if profit > 0:
            expected_profit_tax = profit * self.tax_rules["foyda_solig'i"]["rate"]
            issues.append({
                "type": "PROFIT_TAX",
                "title": "Foyda solig'i",
                "description": f"Taxminiy foyda solig'i: {expected_profit_tax:,.0f} so'm",
                "impact": expected_profit_tax,
                "article": self.tax_rules["foyda_solig'i"]["article"]
            })
        
        risk_level = "LOW" if risk_score >= 70 else "MEDIUM" if risk_score >= 40 else "HIGH"
        
        result = {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "total_revenue": total_revenue,
            "total_expenses": total_expenses,
            "undocumented_expenses": undocumented,
            "issues": issues,
            "calculated_at": datetime.utcnow()
        }
        
        self._save_metric("tax_risk", result)
        
        if risk_level == "HIGH":
            self._create_alert(
                alert_type="TAX_RISK",
                severity="HIGH",
                title="Yuqori soliq xavfi",
                message=f"Soliq xavf darajasi: {risk_score}/100",
                score=risk_score,
                evidence={"issues_count": len(issues)}
            )
        
        return result
    
    def detect_overpayment(self) -> Dict[str, Any]:
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        
        deductible_expenses = sum(e.amount for e in expenses if e.vendor)
        
        actual_taxable = total_revenue - deductible_expenses
        
        potential_deductions = sum(e.amount for e in expenses if not e.vendor) * 0.5
        
        overpayment_risk = potential_deductions * 0.15
        
        result = {
            "total_revenue": total_revenue,
            "deductible_expenses": deductible_expenses,
            "potential_deductions": potential_deductions,
            "overpayment_risk": overpayment_risk,
            "recommendation": f"Hujjatlarni to'g'rilash orqali {overpayment_risk:,.0f} so'm tejash mumkin"
        }
        
        if overpayment_risk > 1000000:
            self._create_alert(
                alert_type="OVERPAYMENT_RISK",
                severity="MEDIUM",
                title="Ortiqcha to'lov xavfi",
                message=f"Taxminan {overpayment_risk:,.0f} so'm ortiqcha to'lash mumkin",
                money_impact=overpayment_risk
            )
        
        self._save_metric("overpayment", result)
        return result
    
    def find_optimization(self) -> List[Dict[str, Any]]:
        optimizations = []
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        
        if total_revenue < self.tax_rules["qqs"]["threshold"]:
            savings = total_revenue * self.tax_rules["qqs"]["rate"]
            optimizations.append({
                "type": "QQS_EXEMPTION",
                "title": "QQSdan ozod bo'lish",
                "description": f"Aylanma {self.tax_rules['qqs']['threshold']:,.0f} so'mdan past - QQS to'lamaslik mumkin",
                "savings": savings,
                "article": self.tax_rules["qqs"]["article"],
                "action": "Soliq inspeksiyasiga ariza bering"
            })
        
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        undocumented = [e for e in expenses if not e.vendor]
        if undocumented:
            potential_savings = sum(e.amount for e in undocumented) * 0.15
            optimizations.append({
                "type": "DOCUMENTATION",
                "title": "Hujjatlashtirish",
                "description": f"{len(undocumented)} ta xarajatni hujjatlashtiring",
                "savings": potential_savings,
                "article": "95-modda",
                "action": "Shartnomalar va cheklar to'plang"
            })
        
        self._save_metric("optimizations", optimizations)
        return optimizations
    
    def explain_law(self, article: str) -> Dict[str, Any]:
        explanations = {
            "243-modda": {
                "title": "QQS (Qo'shilgan qiymat solig'i)",
                "summary": "Yillik aylanma 100 mln so'mdan oshsa, 12% QQS to'lanadi",
                "conditions": [
                    "Aylanma 100 mln so'mdan yuqori",
                    "Tovarlar va xizmatlar sotilganda"
                ],
                "exemptions": [
                    "Eksport operatsiyalari",
                    "Tibbiy xizmatlar",
                    "Ta'lim xizmatlari"
                ]
            },
            "337-modda": {
                "title": "Foyda solig'i",
                "summary": "Sof foydadan 15% soliq to'lanadi",
                "conditions": [
                    "Daromad - xarajat = foyda",
                    "Foyda musbat bo'lganda"
                ],
                "exemptions": [
                    "Kichik biznes uchun imtiyozlar",
                    "IT kompaniyalar uchun chegirmalar"
                ]
            },
            "95-modda": {
                "title": "Xarajatlarni hujjatlashtirish",
                "summary": "Faqat hujjatlashtirilgan xarajatlar soliqdan chegiriladi",
                "conditions": [
                    "Shartnoma mavjud",
                    "Chek yoki faktura mavjud"
                ],
                "exemptions": []
            }
        }
        
        return explanations.get(article, {
            "title": article,
            "summary": "Ma'lumot topilmadi",
            "conditions": [],
            "exemptions": []
        })
    
    def generate_report(self) -> Dict[str, Any]:
        risk = self.analyze_tax_risk()
        overpayment = self.detect_overpayment()
        optimizations = self.find_optimization()
        
        total_savings = sum(o.get("savings", 0) for o in optimizations)
        
        return {
            "date": datetime.utcnow().date().isoformat(),
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"],
            "issues_count": len(risk["issues"]),
            "overpayment_risk": overpayment["overpayment_risk"],
            "potential_savings": total_savings,
            "top_issues": risk["issues"][:3],
            "top_optimizations": optimizations[:3],
            "ai_insight": self._generate_insight(risk, overpayment, optimizations)
        }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        risk = self.analyze_tax_risk()
        overpayment = self.detect_overpayment()
        optimizations = self.find_optimization()
        
        return {
            "tax_risk_score": risk["risk_score"],
            "overpayment_risk": overpayment["overpayment_risk"],
            "issues": risk["issues"],
            "optimizations": optimizations,
            "ai_insight": self._generate_insight(risk, overpayment, optimizations)
        }
    
    def _generate_insight(self, risk: Dict, overpayment: Dict, optimizations: List) -> str:
        if risk["risk_level"] == "HIGH":
            return f"DIQQAT: Soliq xavfi yuqori ({risk['risk_score']}/100). {len(risk['issues'])} ta muammo aniqlandi."
        elif overpayment["overpayment_risk"] > 1000000:
            return f"Hujjatlarni to'g'rilash orqali {overpayment['overpayment_risk']:,.0f} so'm tejash mumkin."
        elif optimizations:
            total = sum(o.get("savings", 0) for o in optimizations)
            return f"{len(optimizations)} ta optimizatsiya imkoniyati: {total:,.0f} so'm tejash mumkin."
        else:
            return "Soliq holati barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      score: float = None, money_impact: float = 0, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="tax",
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
            metric_type="tax",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
