from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from app.models import Expense, Alert, Metric, Company, Order

class CashflowAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
    
    def calculate_runway(self) -> Dict[str, Any]:
        current_balance = self.company.current_balance or 0
        monthly_income = self.company.monthly_income_6m or []
        monthly_expense = self.company.monthly_expense_6m or []
        
        if not monthly_income:
            orders = self.db.query(Order).filter(
                Order.company_id == self.company_id
            ).all()
            monthly_income = [sum(o.revenue or o.order_amount for o in orders) / 6] * 6
        
        if not monthly_expense:
            expenses = self.db.query(Expense).filter(
                Expense.company_id == self.company_id
            ).all()
            monthly_expense = [sum(e.amount for e in expenses) / 6] * 6
        
        avg_income = sum(monthly_income) / len(monthly_income) if monthly_income else 0
        avg_expense = sum(monthly_expense) / len(monthly_expense) if monthly_expense else 0
        
        burn_rate = avg_expense - avg_income
        
        if burn_rate <= 0:
            days_left = 999
        else:
            days_left = int(current_balance / (burn_rate / 30)) if burn_rate > 0 else 999
        
        result = {
            "metric": "runway_days",
            "value": days_left,
            "current_balance": current_balance,
            "avg_income": avg_income,
            "avg_expense": avg_expense,
            "burn_rate": burn_rate,
            "calculated_at": datetime.utcnow().isoformat()
        }
        
        self._save_metric("runway", result)
        
        if days_left < 60:
            self._create_alert(
                alert_type="RUNWAY_WARNING",
                severity="HIGH" if days_left < 30 else "MEDIUM",
                title=f"Pul tugashigacha: {days_left} kun",
                message=f"O'rtacha oyma-oy yo'qotish: {burn_rate:,.0f} so'm",
                money_impact=burn_rate,
                evidence={"days_left": days_left, "burn_rate": burn_rate}
            )
        
        return result
    
    def analyze_expense_weight(self) -> List[Dict[str, Any]]:
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        results = []
        for expense in expenses:
            if expense.amount > 0:
                impact_ratio = expense.linked_revenue / expense.amount if expense.amount > 0 else 0
                
                if impact_ratio < 0.3:
                    status = "HEAVY"
                elif impact_ratio < 0.7:
                    status = "SUSPICIOUS"
                else:
                    status = "PROFITABLE"
                
                expense.impact_ratio = impact_ratio
                expense.status = status
                
                results.append({
                    "expense_id": expense.id,
                    "category": expense.category,
                    "vendor": expense.vendor,
                    "amount": expense.amount,
                    "linked_revenue": expense.linked_revenue,
                    "impact_ratio": impact_ratio,
                    "status": status
                })
                
                if status == "HEAVY" and expense.amount > 1000000:
                    self._create_alert(
                        alert_type="HEAVY_EXPENSE",
                        severity="MEDIUM",
                        title=f"Og'ir xarajat: {expense.category}",
                        message=f"{expense.amount:,.0f} so'm → atigi {expense.linked_revenue:,.0f} so'm daromad",
                        money_impact=expense.amount - expense.linked_revenue,
                        evidence={"expense_id": expense.id, "impact_ratio": impact_ratio}
                    )
        
        self.db.commit()
        return results
    
    def detect_leaks(self) -> List[Dict[str, Any]]:
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        vendor_totals = {}
        for expense in expenses:
            vendor = expense.vendor or "Unknown"
            if vendor not in vendor_totals:
                vendor_totals[vendor] = {"amount": 0, "count": 0}
            vendor_totals[vendor]["amount"] += expense.amount
            vendor_totals[vendor]["count"] += 1
        
        leaks = []
        for vendor, data in vendor_totals.items():
            if data["count"] >= 3:
                monthly_leak = data["amount"]
                leaks.append({
                    "vendor": vendor,
                    "monthly_leak": monthly_leak,
                    "count": data["count"]
                })
                
                if monthly_leak > 1000000:
                    self._create_alert(
                        alert_type="LEAK_DETECTED",
                        severity="MEDIUM",
                        title=f"Sezilmayotgan oqish: {vendor}",
                        message=f"Oyiga {monthly_leak:,.0f} so'm",
                        money_impact=monthly_leak,
                        evidence={"vendor": vendor, "count": data["count"]}
                    )
        
        self._save_metric("leaks", leaks)
        return leaks
    
    def simulate_decision(self, remove_expense_id: int, period_days: int = 60) -> Dict[str, Any]:
        expense = self.db.query(Expense).filter(
            Expense.id == remove_expense_id,
            Expense.company_id == self.company_id
        ).first()
        
        if not expense:
            return {"error": "Expense not found"}
        
        runway_data = self.calculate_runway()
        current_burn_rate = runway_data.get("burn_rate", 0)
        current_runway = runway_data.get("value", 0)
        
        expense_daily = expense.amount / 30
        new_burn_rate = current_burn_rate - expense_daily * 30
        
        current_balance = self.company.current_balance or 0
        if new_burn_rate <= 0:
            new_runway = 999
        else:
            new_runway = int(current_balance / (new_burn_rate / 30))
        
        revenue_impact = expense.linked_revenue / expense.amount if expense.amount > 0 else 0
        
        result = {
            "simulation_id": f"S{datetime.utcnow().timestamp()}",
            "expense_id": remove_expense_id,
            "expense_category": expense.category,
            "expense_amount": expense.amount,
            "current_runway_days": current_runway,
            "new_runway_days": new_runway,
            "runway_change": new_runway - current_runway,
            "revenue_impact_percent": revenue_impact * 100,
            "recommendation": f"Agar {expense.category} to'xtatilsa: Runway +{new_runway - current_runway} kun, daromad -{revenue_impact * 100:.0f}%"
        }
        
        self._save_metric("simulation", result)
        return result
    
    def analyze_causal_map(self) -> List[Dict[str, Any]]:
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).all()
        
        category_data = {}
        for expense in expenses:
            cat = expense.category
            if cat not in category_data:
                category_data[cat] = {"expense": 0, "revenue": 0}
            category_data[cat]["expense"] += expense.amount
            category_data[cat]["revenue"] += expense.linked_revenue
        
        results = []
        for category, data in category_data.items():
            if data["expense"] > 0:
                correlation = data["revenue"] / data["expense"]
                
                impact = "positive" if correlation > 0.5 else "negative" if correlation < 0.3 else "neutral"
                
                results.append({
                    "category": category,
                    "total_expense": data["expense"],
                    "total_revenue": data["revenue"],
                    "correlation": correlation,
                    "impact": impact
                })
        
        self._save_metric("causal_map", results)
        return results
    
    def generate_daily_brief(self) -> Dict[str, Any]:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        today_expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id,
            Expense.expense_date >= start_of_day
        ).all()
        
        today_orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.created_at >= start_of_day
        ).all()
        
        today_income = sum(o.revenue or o.order_amount for o in today_orders)
        today_expense = sum(e.amount for e in today_expenses)
        net = today_income - today_expense
        
        top_categories = {}
        for e in today_expenses:
            cat = e.category
            if cat not in top_categories:
                top_categories[cat] = 0
            top_categories[cat] += e.amount
        
        sorted_cats = sorted(top_categories.items(), key=lambda x: x[1], reverse=True)
        main_causes = [f"{cat}" for cat, _ in sorted_cats[:2]]
        
        result = {
            "date": today.isoformat(),
            "today_income": today_income,
            "today_expense": today_expense,
            "net": net,
            "main_causes": main_causes,
            "message": f"Bugun: {'+' if net >= 0 else ''}{net:,.0f} so'm" + (f"\nSabab: {' + '.join(main_causes)}" if main_causes else "")
        }
        
        self._save_metric("daily_cash_brief", result)
        return result
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        runway = self.calculate_runway()
        daily = self.generate_daily_brief()
        heavy = self.analyze_expense_weight()
        leaks = self.detect_leaks()
        
        heavy_expenses = [e for e in heavy if e["status"] == "HEAVY"][:5]
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).order_by(Order.created_at.desc()).limit(30).all()
        
        expenses = self.db.query(Expense).filter(
            Expense.company_id == self.company_id
        ).order_by(Expense.expense_date.desc()).limit(30).all()
        
        chart_data = []
        for i in range(7):
            date = datetime.utcnow().date() - timedelta(days=6-i)
            day_orders = [o for o in orders if o.created_at and o.created_at.date() == date]
            day_expenses = [e for e in expenses if e.expense_date and e.expense_date.date() == date]
            
            income = sum(o.revenue or o.order_amount for o in day_orders)
            expense = sum(e.amount for e in day_expenses)
            
            chart_data.append({
                "date": date.isoformat(),
                "income": income,
                "expense": expense,
                "net": income - expense
            })
        
        return {
            "runway_days": runway.get("value", 0),
            "today_net": daily.get("net", 0),
            "burn_rate": runway.get("burn_rate", 0),
            "heavy_expenses": heavy_expenses,
            "leaks": leaks[:5],
            "cashflow_chart": chart_data,
            "ai_insight": self._generate_insight(runway, heavy_expenses, leaks)
        }
    
    def _generate_insight(self, runway: Dict, heavy: List, leaks: List) -> str:
        days = runway.get("value", 999)
        if days < 30:
            return f"DIQQAT: Pul tugashigacha faqat {days} kun qoldi. Zudlik bilan xarajatlarni kamaytiring."
        elif heavy:
            return f"{len(heavy)} ta og'ir xarajat aniqlandi. Ularni tekshirish tavsiya etiladi."
        elif leaks:
            total_leak = sum(l["monthly_leak"] for l in leaks)
            return f"Oylik {total_leak:,.0f} so'm sezilmayotgan oqish mavjud."
        else:
            return "Pul oqimi holati barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      money_impact: float = 0, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="cashflow",
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            money_impact=money_impact,
            evidence=evidence or {},
            generated_at=datetime.utcnow()
        )
        self.db.add(alert)
        self.db.commit()
    
    def _save_metric(self, metric_name: str, value: Any):
        metric = Metric(
            company_id=self.company_id,
            metric_type="cashflow",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
