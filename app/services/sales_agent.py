from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from app.models import Order, Customer, Alert, Metric, Company
from app.models.order import OrderStatus, RiskLevel

class SalesAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
    
    def calculate_order_risk(self, order: Order) -> Dict[str, Any]:
        risk_score = 100
        reasons = []
        
        if order.prepayment_amount == 0:
            risk_score -= 30
            reasons.append("Oldindan to'lov yo'q")
        
        customer = None
        if order.customer_id:
            customer = self.db.query(Customer).filter(Customer.id == order.customer_id).first()
        
        if customer and customer.total_orders > 0:
            cancel_rate = customer.cancelled_orders / customer.total_orders
            if cancel_rate > 0.4:
                risk_score -= 25
                reasons.append(f"Mijoz oldin {int(cancel_rate * 100)}% zakazni bekor qilgan")
            
            if customer.avg_profit_per_order < 100000:
                risk_score -= 15
                reasons.append("Past foyda tarixi")
        
        order_hour = order.order_time.hour if order.order_time else datetime.utcnow().hour
        if order_hour >= 21 or order_hour < 6:
            risk_score -= 10
            reasons.append("Kechki vaqtda berilgan")
        
        if order.order_source == "telegram":
            risk_score -= 5
            reasons.append("Telegram orqali")
        
        risk_score = max(0, min(100, risk_score))
        
        if risk_score < 40:
            risk_level = RiskLevel.HIGH.value
        elif risk_score < 60:
            risk_level = RiskLevel.MEDIUM.value
        else:
            risk_level = RiskLevel.LOW.value
        
        recommendation = ""
        if risk_level == RiskLevel.HIGH.value:
            recommendation = "Tavsiya: yetkazishdan oldin 10-20% avans talab qiling."
        elif risk_level == RiskLevel.MEDIUM.value:
            recommendation = "Tavsiya: mijoz bilan bog'lanib, buyurtmani tasdiqlang."
        
        order.risk_score = risk_score
        order.risk_level = risk_level
        order.risk_reasons = "; ".join(reasons)
        self.db.commit()
        
        if risk_level == RiskLevel.HIGH.value:
            self._create_alert(
                alert_type="ORDER_RISK",
                severity="HIGH",
                title=f"Xavfli zakaz #{order.id}",
                message=f"Zakaz xavfi: YUQORI ({risk_score}/100)",
                recommendation=recommendation,
                score=risk_score,
                reasons=reasons,
                evidence={"order_id": order.id, "amount": order.order_amount}
            )
        
        return {
            "order_id": order.id,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "reasons": reasons,
            "recommendation": recommendation,
            "generated_at": datetime.utcnow()
        }
    
    def analyze_loss_customers(self) -> List[Dict[str, Any]]:
        customers = self.db.query(Customer).filter(
            Customer.company_id == self.company_id
        ).all()
        
        loss_customers = []
        for customer in customers:
            if customer.total_orders == 0:
                continue
            
            profit = customer.total_revenue - customer.total_cost
            cancel_rate = customer.cancelled_orders / customer.total_orders if customer.total_orders > 0 else 0
            
            if profit < 0 and cancel_rate > 0.3:
                customer.loss_amount = profit
                customer.cancel_rate = cancel_rate
                customer.status = "LOSS_CUSTOMER"
                
                loss_customers.append({
                    "customer_id": customer.id,
                    "name": customer.name,
                    "loss_amount": profit,
                    "cancel_rate": cancel_rate,
                    "total_orders": customer.total_orders,
                    "status": "LOSS_CUSTOMER"
                })
        
        self.db.commit()
        
        if loss_customers:
            self._create_alert(
                alert_type="LOSS_CUSTOMERS",
                severity="MEDIUM",
                title=f"{len(loss_customers)} ta zararli mijoz aniqlandi",
                message=f"Jami zarar: {sum(c['loss_amount'] for c in loss_customers):,.0f} so'm",
                recommendation="Tavsiya: faqat oldindan to'lov bilan ishlash.",
                reasons=[f"{c['name']}: {c['loss_amount']:,.0f} so'm zarar" for c in loss_customers[:5]],
                evidence={"count": len(loss_customers)}
            )
        
        return loss_customers
    
    def analyze_sales_channels(self) -> Dict[str, Dict[str, float]]:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.created_at >= start_of_day - timedelta(days=30)
        ).all()
        
        channels = {}
        for order in orders:
            source = order.order_source or "other"
            if source not in channels:
                channels[source] = {
                    "orders_count": 0,
                    "revenue": 0,
                    "cost": 0,
                    "refunds": 0,
                    "net_profit": 0
                }
            
            channels[source]["orders_count"] += 1
            channels[source]["revenue"] += order.revenue or order.order_amount
            channels[source]["cost"] += order.cost or 0
            channels[source]["refunds"] += order.refund_amount or 0
        
        for source in channels:
            ch = channels[source]
            ch["net_profit"] = ch["revenue"] - ch["cost"] - ch["refunds"]
        
        self._save_metric("channel_analysis", channels)
        
        return channels
    
    def detect_fraud_orders(self) -> List[Dict[str, Any]]:
        ten_minutes_ago = datetime.utcnow() - timedelta(minutes=10)
        
        recent_orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.created_at >= ten_minutes_ago
        ).all()
        
        ip_counts = {}
        for order in recent_orders:
            ip = order.ip_address or "unknown"
            if ip not in ip_counts:
                ip_counts[ip] = []
            ip_counts[ip].append(order)
        
        fraud_alerts = []
        for ip, orders in ip_counts.items():
            if len(orders) > 5:
                no_prepayment = sum(1 for o in orders if o.prepayment_amount == 0)
                
                confidence = min(0.95, 0.5 + (len(orders) - 5) * 0.1 + (no_prepayment / len(orders)) * 0.2)
                
                fraud_alerts.append({
                    "alert_type": "POSSIBLE_FRAUD",
                    "ip_address": ip,
                    "order_count": len(orders),
                    "confidence": confidence,
                    "orders": [o.id for o in orders]
                })
                
                self._create_alert(
                    alert_type="FRAUD_DETECTION",
                    severity="HIGH",
                    title="Soxta zakaz oqimi aniqlandi",
                    message=f"So'nggi 10 daqiqada {ip} IP'dan {len(orders)} ta zakaz",
                    recommendation="Tekshiruv tavsiya etiladi.",
                    confidence=confidence,
                    evidence={"ip": ip, "count": len(orders)}
                )
        
        return fraud_alerts
    
    def analyze_funnel(self) -> List[Dict[str, Any]]:
        steps = [
            {"step": "visit", "name": "Saytga kirish"},
            {"step": "product_view", "name": "Mahsulot ko'rish"},
            {"step": "add_to_cart", "name": "Savatga qo'shish"},
            {"step": "checkout", "name": "To'lov sahifasi"},
            {"step": "payment", "name": "To'lov"},
            {"step": "completed", "name": "Yakunlangan"}
        ]
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).all()
        
        total = len(orders) if orders else 100
        completed = len([o for o in orders if o.status == OrderStatus.COMPLETED.value])
        cancelled = len([o for o in orders if o.status == OrderStatus.CANCELLED.value])
        
        funnel_data = []
        current = total
        for i, step in enumerate(steps):
            if i == len(steps) - 1:
                entered = current
                completed_step = completed
            else:
                entered = current
                drop = int(current * (0.1 + i * 0.05))
                completed_step = current - drop
                current = completed_step
            
            drop_rate = (entered - completed_step) / entered if entered > 0 else 0
            
            funnel_data.append({
                "step": step["step"],
                "name": step["name"],
                "entered": entered,
                "completed": completed_step,
                "drop_rate": drop_rate
            })
        
        max_drop = max(funnel_data, key=lambda x: x["drop_rate"])
        if max_drop["drop_rate"] > 0.2:
            self._create_alert(
                alert_type="FUNNEL_DROP",
                severity="MEDIUM",
                title=f"{max_drop['name']} bosqichida yo'qotish",
                message=f"{int(max_drop['drop_rate'] * 100)}% mijoz chiqib ketmoqda",
                recommendation="UX tahlili tavsiya etiladi.",
                evidence={"step": max_drop["step"], "drop_rate": max_drop["drop_rate"]}
            )
        
        return funnel_data
    
    def generate_daily_report(self) -> Dict[str, Any]:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.created_at >= start_of_day
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        total_cost = sum(o.cost or 0 for o in orders)
        total_refunds = sum(o.refund_amount or 0 for o in orders)
        
        profit = total_revenue - total_cost - total_refunds
        
        risky_orders = [o for o in orders if o.risk_level == RiskLevel.HIGH.value]
        
        loss_customers = self.db.query(Customer).filter(
            Customer.company_id == self.company_id,
            Customer.status == "LOSS_CUSTOMER"
        ).count()
        
        channels = self.analyze_sales_channels()
        main_issue = ""
        if risky_orders:
            tg_risky = len([o for o in risky_orders if o.order_source == "telegram"])
            if tg_risky > len(risky_orders) / 2:
                main_issue = "oldindan to'lovsiz TG zakazlar"
        
        report = {
            "date": today.isoformat(),
            "profit": profit,
            "loss": total_refunds + (total_cost - total_revenue if total_cost > total_revenue else 0),
            "risky_orders_count": len(risky_orders),
            "loss_customers_count": loss_customers,
            "main_issue": main_issue,
            "channels": channels,
            "generated_at": datetime.utcnow()
        }
        
        self._save_metric("daily_sales_report", report)
        
        return report
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.created_at >= start_of_day
        ).all()
        
        total_revenue = sum(o.revenue or o.order_amount for o in orders)
        total_cost = sum(o.cost or 0 for o in orders)
        today_profit = total_revenue - total_cost
        
        risky_orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.risk_level == RiskLevel.HIGH.value
        ).count()
        
        loss_customers = self.db.query(Customer).filter(
            Customer.company_id == self.company_id,
            Customer.status == "LOSS_CUSTOMER"
        ).count()
        
        channels = self.analyze_sales_channels()
        
        recent_orders = self.db.query(Order).filter(
            Order.company_id == self.company_id
        ).order_by(Order.created_at.desc()).limit(10).all()
        
        return {
            "today_profit": today_profit,
            "risky_orders_count": risky_orders,
            "loss_customers_count": loss_customers,
            "orders_by_source": channels,
            "recent_orders": [
                {
                    "id": o.id,
                    "amount": o.order_amount,
                    "source": o.order_source,
                    "risk_score": o.risk_score,
                    "risk_level": o.risk_level,
                    "status": o.status,
                    "created_at": o.created_at.isoformat() if o.created_at else None
                }
                for o in recent_orders
            ],
            "ai_insight": self._generate_insight()
        }
    
    def _generate_insight(self) -> str:
        risky = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.risk_level == RiskLevel.HIGH.value
        ).count()
        
        tg_orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.order_source == "telegram",
            Order.prepayment_amount == 0
        ).count()
        
        if tg_orders > 0:
            return f"Bugun TG'dagi oldindan to'lovsiz zakazlar zarar keltiryapti. {risky} ta xavfli zakaz mavjud."
        elif risky > 0:
            return f"Bugun {risky} ta xavfli zakaz aniqlandi. Tekshiruv tavsiya etiladi."
        else:
            return "Bugun savdo holati barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      recommendation: str = "", score: float = None, confidence: float = None,
                      reasons: List[str] = None, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="sales",
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            recommendation=recommendation,
            score=score,
            confidence=confidence,
            reasons=reasons or [],
            evidence=evidence or {},
            generated_at=datetime.utcnow()
        )
        self.db.add(alert)
        self.db.commit()
    
    def _save_metric(self, metric_name: str, value: Any):
        metric = Metric(
            company_id=self.company_id,
            metric_type="sales",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
