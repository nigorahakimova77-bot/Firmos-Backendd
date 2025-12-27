from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.models import Campaign, Order, Alert, Metric, Company

class MarketingAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
    
    def calculate_real_roi(self) -> List[Dict[str, Any]]:
        campaigns = self.db.query(Campaign).filter(
            Campaign.company_id == self.company_id
        ).all()
        
        results = []
        for campaign in campaigns:
            if campaign.spend > 0:
                gross_roi = (campaign.revenue - campaign.spend) / campaign.spend * 100
                
                orders = self.db.query(Order).filter(
                    Order.company_id == self.company_id,
                    Order.order_source == campaign.channel
                ).all()
                
                refunds = sum(o.refund_amount or 0 for o in orders)
                costs = sum(o.cost or 0 for o in orders)
                
                net_revenue = campaign.revenue - refunds - costs
                real_roi = (net_revenue - campaign.spend) / campaign.spend * 100 if campaign.spend > 0 else 0
                
                cac = campaign.spend / campaign.conversions if campaign.conversions > 0 else 0
                
                campaign.real_roi = real_roi
                campaign.cac = cac
                
                results.append({
                    "campaign_id": campaign.id,
                    "name": campaign.name,
                    "channel": campaign.channel,
                    "spend": campaign.spend,
                    "revenue": campaign.revenue,
                    "net_revenue": net_revenue,
                    "gross_roi": gross_roi,
                    "real_roi": real_roi,
                    "cac": cac,
                    "conversions": campaign.conversions
                })
                
                if real_roi < 0:
                    self._create_alert(
                        alert_type="NEGATIVE_ROI",
                        severity="HIGH",
                        title=f"Salbiy ROI: {campaign.name}",
                        message=f"Haqiqiy ROI: {real_roi:.1f}%",
                        money_impact=campaign.spend - net_revenue,
                        evidence={"campaign_id": campaign.id, "real_roi": real_roi}
                    )
        
        self.db.commit()
        self._save_metric("roi_analysis", results)
        return results
    
    def analyze_cac(self) -> Dict[str, Any]:
        campaigns = self.db.query(Campaign).filter(
            Campaign.company_id == self.company_id
        ).all()
        
        total_spend = sum(c.spend for c in campaigns)
        total_conversions = sum(c.conversions for c in campaigns)
        
        avg_cac = total_spend / total_conversions if total_conversions > 0 else 0
        
        orders = self.db.query(Order).filter(
            Order.company_id == self.company_id,
            Order.status == "completed"
        ).all()
        
        avg_order_value = sum(o.order_amount for o in orders) / len(orders) if orders else 0
        avg_profit = sum((o.revenue or o.order_amount) - (o.cost or 0) for o in orders) / len(orders) if orders else 0
        
        cac_ratio = avg_cac / avg_profit if avg_profit > 0 else 999
        
        result = {
            "avg_cac": avg_cac,
            "avg_order_value": avg_order_value,
            "avg_profit_per_order": avg_profit,
            "cac_to_profit_ratio": cac_ratio,
            "is_healthy": cac_ratio < 0.3,
            "recommendation": "CAC sog'lom" if cac_ratio < 0.3 else "CAC juda yuqori - optimizatsiya kerak"
        }
        
        if cac_ratio > 0.5:
            self._create_alert(
                alert_type="HIGH_CAC",
                severity="MEDIUM",
                title="CAC juda yuqori",
                message=f"Mijoz jalb qilish narxi foydaning {cac_ratio*100:.0f}% ni tashkil qilmoqda",
                money_impact=avg_cac * total_conversions * 0.3
            )
        
        self._save_metric("cac_analysis", result)
        return result
    
    def find_best_campaign(self) -> Dict[str, Any]:
        roi_data = self.calculate_real_roi()
        
        if not roi_data:
            return {"message": "Kampaniyalar topilmadi"}
        
        best = max(roi_data, key=lambda x: x["real_roi"])
        worst = min(roi_data, key=lambda x: x["real_roi"])
        
        return {
            "best_campaign": {
                "name": best["name"],
                "channel": best["channel"],
                "real_roi": best["real_roi"],
                "net_revenue": best["net_revenue"]
            },
            "worst_campaign": {
                "name": worst["name"],
                "channel": worst["channel"],
                "real_roi": worst["real_roi"],
                "net_revenue": worst["net_revenue"]
            },
            "recommendation": f"Byudjetni {best['name']} ga ko'chiring, {worst['name']} ni to'xtating"
        }
    
    def recommend_budget(self) -> List[Dict[str, Any]]:
        roi_data = self.calculate_real_roi()
        
        if not roi_data:
            return []
        
        total_budget = sum(c["spend"] for c in roi_data)
        
        sorted_campaigns = sorted(roi_data, key=lambda x: x["real_roi"], reverse=True)
        
        recommendations = []
        remaining_budget = total_budget
        
        for i, campaign in enumerate(sorted_campaigns):
            if campaign["real_roi"] > 50:
                new_budget = min(remaining_budget * 0.4, campaign["spend"] * 2)
                action = "INCREASE"
            elif campaign["real_roi"] > 0:
                new_budget = campaign["spend"]
                action = "MAINTAIN"
            else:
                new_budget = 0
                action = "STOP"
            
            recommendations.append({
                "campaign_name": campaign["name"],
                "current_budget": campaign["spend"],
                "recommended_budget": new_budget,
                "action": action,
                "expected_roi": campaign["real_roi"],
                "reason": f"ROI: {campaign['real_roi']:.1f}%"
            })
            
            remaining_budget -= new_budget
        
        self._save_metric("budget_recommendations", recommendations)
        return recommendations
    
    def analyze_channel_performance(self) -> Dict[str, Dict[str, Any]]:
        campaigns = self.db.query(Campaign).filter(
            Campaign.company_id == self.company_id
        ).all()
        
        channels = {}
        for campaign in campaigns:
            ch = campaign.channel
            if ch not in channels:
                channels[ch] = {
                    "total_spend": 0,
                    "total_revenue": 0,
                    "total_conversions": 0,
                    "campaigns_count": 0
                }
            
            channels[ch]["total_spend"] += campaign.spend
            channels[ch]["total_revenue"] += campaign.revenue
            channels[ch]["total_conversions"] += campaign.conversions
            channels[ch]["campaigns_count"] += 1
        
        for ch in channels:
            data = channels[ch]
            data["roi"] = (data["total_revenue"] - data["total_spend"]) / data["total_spend"] * 100 if data["total_spend"] > 0 else 0
            data["avg_cac"] = data["total_spend"] / data["total_conversions"] if data["total_conversions"] > 0 else 0
        
        self._save_metric("channel_performance", channels)
        return channels
    
    def generate_report(self) -> Dict[str, Any]:
        roi_data = self.calculate_real_roi()
        cac_data = self.analyze_cac()
        best = self.find_best_campaign()
        channels = self.analyze_channel_performance()
        
        total_spend = sum(c["spend"] for c in roi_data)
        total_revenue = sum(c["net_revenue"] for c in roi_data)
        overall_roi = (total_revenue - total_spend) / total_spend * 100 if total_spend > 0 else 0
        
        return {
            "date": datetime.utcnow().date().isoformat(),
            "overall_roi": overall_roi,
            "total_spend": total_spend,
            "total_revenue": total_revenue,
            "avg_cac": cac_data["avg_cac"],
            "best_campaign": best.get("best_campaign"),
            "worst_campaign": best.get("worst_campaign"),
            "channels": channels,
            "ai_insight": self._generate_insight(roi_data, cac_data, best)
        }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        roi_data = self.calculate_real_roi()
        best = self.find_best_campaign()
        recommendations = self.recommend_budget()
        
        total_spend = sum(c["spend"] for c in roi_data) if roi_data else 0
        total_revenue = sum(c["net_revenue"] for c in roi_data) if roi_data else 0
        overall_roi = (total_revenue - total_spend) / total_spend * 100 if total_spend > 0 else 0
        
        return {
            "total_roi": overall_roi,
            "best_campaign": best.get("best_campaign", {}).get("name"),
            "campaigns": [
                {
                    "id": c["campaign_id"],
                    "name": c["name"],
                    "channel": c["channel"],
                    "spend": c["spend"],
                    "revenue": c["net_revenue"],
                    "roi": c["real_roi"],
                    "status": "PROFITABLE" if c["real_roi"] > 0 else "LOSS"
                }
                for c in roi_data
            ],
            "recommendations": recommendations[:3],
            "ai_insight": self._generate_insight(roi_data, {}, best)
        }
    
    def _generate_insight(self, roi_data: List, cac_data: Dict, best: Dict) -> str:
        if not roi_data:
            return "Kampaniyalar ma'lumoti yo'q."
        
        negative_roi = [c for c in roi_data if c["real_roi"] < 0]
        if negative_roi:
            total_loss = sum(c["spend"] - c["net_revenue"] for c in negative_roi)
            return f"{len(negative_roi)} ta kampaniya zarar keltirmoqda. Jami yo'qotish: {total_loss:,.0f} so'm"
        
        if best.get("best_campaign"):
            return f"Eng foydali kampaniya: {best['best_campaign']['name']} (ROI: {best['best_campaign']['real_roi']:.1f}%)"
        
        return "Marketing holati barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      money_impact: float = 0, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="marketing",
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
            metric_type="marketing",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
