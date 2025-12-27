from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.models import SecurityEvent, Alert, Metric, Company

class CybersecurityAgentService:
    def __init__(self, db: Session, company_id: int):
        self.db = db
        self.company_id = company_id
        self.company = db.query(Company).filter(Company.id == company_id).first()
    
    def detect_login_anomaly(self, ip: str, user_agent: str, login_time: datetime = None) -> Dict[str, Any]:
        login_time = login_time or datetime.utcnow()
        
        hour = login_time.hour
        is_unusual_time = hour >= 23 or hour < 5
        
        recent_events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id,
            SecurityEvent.event_type == "login",
            SecurityEvent.created_at >= datetime.utcnow() - timedelta(hours=24)
        ).all()
        
        known_ips = set(e.ip_address for e in recent_events if e.ip_address)
        is_new_ip = ip not in known_ips
        
        confidence = 0.3
        if is_unusual_time:
            confidence += 0.3
        if is_new_ip:
            confidence += 0.3
        
        is_anomaly = confidence >= 0.6
        
        if is_anomaly:
            event = SecurityEvent(
                company_id=self.company_id,
                event_type="login_anomaly",
                severity="MEDIUM",
                title="Kirish anomaliyasi",
                description=f"Noodatiy vaqt yoki yangi IP: {ip}",
                ip_address=ip,
                user_agent=user_agent,
                confidence=confidence,
                event_time=login_time
            )
            self.db.add(event)
            self.db.commit()
            
            self._create_alert(
                alert_type="LOGIN_ANOMALY",
                severity="MEDIUM",
                title="Kirish anomaliyasi aniqlandi",
                message=f"IP: {ip}, Vaqt: {login_time.strftime('%H:%M')}",
                confidence=confidence,
                evidence={"ip": ip, "time": login_time.isoformat(), "is_new_ip": is_new_ip}
            )
        
        return {
            "is_anomaly": is_anomaly,
            "confidence": confidence,
            "reasons": {
                "unusual_time": is_unusual_time,
                "new_ip": is_new_ip
            }
        }
    
    def detect_bot_traffic(self) -> Dict[str, Any]:
        five_minutes_ago = datetime.utcnow() - timedelta(minutes=5)
        
        events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id,
            SecurityEvent.event_type == "request",
            SecurityEvent.created_at >= five_minutes_ago
        ).all()
        
        ip_counts = {}
        for event in events:
            ip = event.ip_address or "unknown"
            if ip not in ip_counts:
                ip_counts[ip] = 0
            ip_counts[ip] += 1
        
        total_requests = len(events)
        unique_ips = len(ip_counts)
        
        is_bot = False
        confidence = 0.0
        
        if unique_ips > 0:
            ratio = total_requests / unique_ips
            if ratio > 50:
                is_bot = True
                confidence = min(0.95, 0.5 + (ratio - 50) * 0.01)
        
        if is_bot:
            event = SecurityEvent(
                company_id=self.company_id,
                event_type="bot_traffic",
                severity="HIGH",
                title="Bot faolligi aniqlandi",
                description=f"So'rovlar: {total_requests}, IP'lar: {unique_ips}",
                requests_per_min=int(total_requests / 5),
                unique_ips=unique_ips,
                confidence=confidence,
                event_time=datetime.utcnow()
            )
            self.db.add(event)
            self.db.commit()
            
            self._create_alert(
                alert_type="BOT_TRAFFIC",
                severity="HIGH",
                title="Bot faolligi",
                message="Trafik sun'iy ko'rinmoqda",
                confidence=confidence,
                evidence={"requests": total_requests, "unique_ips": unique_ips}
            )
        
        return {
            "is_bot": is_bot,
            "confidence": confidence,
            "requests_per_min": int(total_requests / 5) if total_requests > 0 else 0,
            "unique_ips": unique_ips
        }
    
    def detect_data_leak_risk(self, endpoint: str, data_size_mb: float, request_time: datetime = None) -> Dict[str, Any]:
        request_time = request_time or datetime.utcnow()
        
        hour = request_time.hour
        is_unusual_time = hour >= 22 or hour < 6
        
        is_large_export = data_size_mb > 50
        is_sensitive_endpoint = "export" in endpoint.lower() or "download" in endpoint.lower()
        
        risk_score = 0
        if is_unusual_time:
            risk_score += 30
        if is_large_export:
            risk_score += 40
        if is_sensitive_endpoint:
            risk_score += 20
        
        is_risk = risk_score >= 60
        
        if is_risk:
            event = SecurityEvent(
                company_id=self.company_id,
                event_type="data_leak_risk",
                severity="HIGH",
                title="Ma'lumot sizish xavfi",
                description=f"Katta hajmli eksport: {data_size_mb}MB, {endpoint}",
                endpoint=endpoint,
                data_size_mb=data_size_mb,
                confidence=risk_score / 100,
                event_time=request_time
            )
            self.db.add(event)
            self.db.commit()
            
            self._create_alert(
                alert_type="DATA_LEAK_RISK",
                severity="HIGH",
                title="Ma'lumot chiqishi xavfi",
                message=f"Katta hajmli eksport tunda bajarildi: {data_size_mb}MB",
                confidence=risk_score / 100,
                evidence={"endpoint": endpoint, "size_mb": data_size_mb, "time": request_time.isoformat()}
            )
        
        return {
            "is_risk": is_risk,
            "risk_score": risk_score,
            "reasons": {
                "unusual_time": is_unusual_time,
                "large_export": is_large_export,
                "sensitive_endpoint": is_sensitive_endpoint
            }
        }
    
    def calculate_tech_cash_impact(self, downtime_minutes: int, avg_revenue_per_minute: float = 18000) -> Dict[str, Any]:
        loss = downtime_minutes * avg_revenue_per_minute
        
        result = {
            "downtime_minutes": downtime_minutes,
            "avg_revenue_per_minute": avg_revenue_per_minute,
            "estimated_loss": loss,
            "message": f"Taxminiy yo'qotish: {loss:,.0f} so'm"
        }
        
        if loss > 500000:
            self._create_alert(
                alert_type="TECH_IMPACT",
                severity="HIGH",
                title="Texnik nosozlik pul ta'siri",
                message=f"Taxminiy yo'qotish: {loss:,.0f} so'm",
                money_impact=loss,
                evidence={"downtime_minutes": downtime_minutes}
            )
        
        self._save_metric("tech_impact", result)
        return result
    
    def calculate_infra_health(self, cpu: float = 50, ram: float = 60, errors: int = 0) -> Dict[str, Any]:
        cpu_score = max(0, 100 - cpu)
        ram_score = max(0, 100 - ram)
        error_score = max(0, 100 - errors * 5)
        
        health_score = int((cpu_score * 0.3 + ram_score * 0.3 + error_score * 0.4))
        
        if health_score >= 70:
            status = "GOOD"
        elif health_score >= 40:
            status = "WARNING"
        else:
            status = "CRITICAL"
        
        result = {
            "health_score": health_score,
            "status": status,
            "cpu_usage": cpu,
            "ram_usage": ram,
            "error_count": errors,
            "message": f"Server holati: {status} ({health_score}/100)"
        }
        
        if status == "CRITICAL":
            self._create_alert(
                alert_type="INFRA_HEALTH",
                severity="HIGH",
                title="Server holati yomon",
                message=f"Health score: {health_score}/100",
                score=health_score,
                evidence={"cpu": cpu, "ram": ram, "errors": errors}
            )
        
        self._save_metric("infra_health", result)
        return result
    
    def calculate_security_risk_score(self) -> Dict[str, Any]:
        events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id,
            SecurityEvent.created_at >= datetime.utcnow() - timedelta(days=7),
            SecurityEvent.is_resolved == 0
        ).all()
        
        critical = len([e for e in events if e.severity == "HIGH"])
        medium = len([e for e in events if e.severity == "MEDIUM"])
        low = len([e for e in events if e.severity == "LOW"])
        
        risk_score = min(100, critical * 20 + medium * 10 + low * 5)
        
        if risk_score >= 70:
            risk_level = "HIGH"
        elif risk_score >= 40:
            risk_level = "MEDIUM"
        else:
            risk_level = "LOW"
        
        result = {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "critical_count": critical,
            "medium_count": medium,
            "low_count": low,
            "message": f"Xavfsizlik xavfi: {risk_level} ({risk_score}/100)"
        }
        
        self._save_metric("security_risk", result)
        return result
    
    def get_audit_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id
        ).order_by(SecurityEvent.created_at.desc()).limit(limit).all()
        
        return [
            {
                "event_id": e.id,
                "event_type": e.event_type,
                "severity": e.severity,
                "title": e.title,
                "description": e.description,
                "ip_address": e.ip_address,
                "evidence": e.evidence,
                "event_time": e.event_time.isoformat() if e.event_time else None,
                "is_resolved": e.is_resolved
            }
            for e in events
        ]
    
    def get_recurring_threats(self) -> List[Dict[str, Any]]:
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id,
            SecurityEvent.created_at >= week_ago
        ).all()
        
        ip_threats = {}
        for event in events:
            if event.ip_address and event.severity in ["HIGH", "MEDIUM"]:
                ip = event.ip_address
                if ip not in ip_threats:
                    ip_threats[ip] = 0
                ip_threats[ip] += 1
        
        recurring = [
            {"ip": ip, "count": count, "message": f"Oxirgi 7 kunda {ip} IP'dan {count} marta urinish"}
            for ip, count in ip_threats.items()
            if count >= 3
        ]
        
        return recurring
    
    def generate_daily_summary(self) -> Dict[str, Any]:
        today = datetime.utcnow().date()
        start_of_day = datetime.combine(today, datetime.min.time())
        
        events = self.db.query(SecurityEvent).filter(
            SecurityEvent.company_id == self.company_id,
            SecurityEvent.created_at >= start_of_day
        ).all()
        
        critical = len([e for e in events if e.severity == "HIGH"])
        medium = len([e for e in events if e.severity == "MEDIUM"])
        
        return {
            "date": today.isoformat(),
            "critical_events": critical,
            "medium_events": medium,
            "total_events": len(events),
            "message": f"Bugun: {critical} ta kritik hodisa, {medium} ta o'rta xavf"
        }
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        risk = self.calculate_security_risk_score()
        infra = self.calculate_infra_health()
        summary = self.generate_daily_summary()
        audit = self.get_audit_log(10)
        recurring = self.get_recurring_threats()
        
        return {
            "security_score": 100 - risk["risk_score"],
            "critical_events": summary["critical_events"],
            "recent_events": audit,
            "infra_health": infra,
            "recurring_threats": recurring,
            "ai_insight": self._generate_insight(risk, summary, recurring)
        }
    
    def _generate_insight(self, risk: Dict, summary: Dict, recurring: List) -> str:
        if summary["critical_events"] > 0:
            return f"DIQQAT: Bugun {summary['critical_events']} ta kritik xavfsizlik hodisasi aniqlandi."
        elif recurring:
            return f"Oxirgi 7 kunda {len(recurring)} ta IP'dan takroriy hujum urinishlari."
        elif risk["risk_level"] == "HIGH":
            return f"Xavfsizlik xavfi yuqori ({risk['risk_score']}/100). Tekshiruv zarur."
        else:
            return "Xavfsizlik holati barqaror."
    
    def _create_alert(self, alert_type: str, severity: str, title: str, message: str,
                      confidence: float = None, money_impact: float = 0, evidence: Dict = None):
        alert = Alert(
            company_id=self.company_id,
            agent_type="cybersecurity",
            alert_type=alert_type,
            severity=severity,
            title=title,
            message=message,
            confidence=confidence,
            money_impact=money_impact,
            evidence=evidence or {},
            generated_at=datetime.utcnow()
        )
        self.db.add(alert)
        self.db.commit()
    
    def _save_metric(self, metric_name: str, value: Any):
        metric = Metric(
            company_id=self.company_id,
            metric_type="cybersecurity",
            metric_name=metric_name,
            json_value=value,
            calculated_at=datetime.utcnow()
        )
        self.db.add(metric)
        self.db.commit()
