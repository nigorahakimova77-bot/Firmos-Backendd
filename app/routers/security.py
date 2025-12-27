from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, SecurityEvent
from app.schemas.security import SecurityEventCreate, SecurityEventResponse
from app.utils.auth import get_current_user
from app.services.cybersecurity_agent import CybersecurityAgentService

router = APIRouter(prefix="/security", tags=["security"])

@router.post("/events", response_model=SecurityEventResponse)
async def create_security_event(
    event_data: SecurityEventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = SecurityEvent(
        company_id=current_user.company_id,
        event_type=event_data.event_type,
        title=event_data.title,
        description=event_data.description,
        ip_address=event_data.ip_address,
        endpoint=event_data.endpoint,
        requests_per_min=event_data.requests_per_min,
        unique_ips=event_data.unique_ips,
        data_size_mb=event_data.data_size_mb,
        event_time=datetime.utcnow()
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    
    return event

@router.get("/events", response_model=List[SecurityEventResponse])
async def get_security_events(
    skip: int = 0,
    limit: int = 100,
    severity: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(SecurityEvent).filter(SecurityEvent.company_id == current_user.company_id)
    
    if severity:
        query = query.filter(SecurityEvent.severity == severity)
    
    events = query.order_by(SecurityEvent.created_at.desc()).offset(skip).limit(limit).all()
    
    return events

@router.get("/events/{event_id}", response_model=SecurityEventResponse)
async def get_security_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = db.query(SecurityEvent).filter(
        SecurityEvent.id == event_id,
        SecurityEvent.company_id == current_user.company_id
    ).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    return event

@router.put("/events/{event_id}/resolve")
async def resolve_security_event(
    event_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = db.query(SecurityEvent).filter(
        SecurityEvent.id == event_id,
        SecurityEvent.company_id == current_user.company_id
    ).first()
    
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    event.is_resolved = 1
    db.commit()
    
    return {"message": "Event resolved"}

@router.post("/check/login-anomaly")
async def check_login_anomaly(
    ip: str,
    user_agent: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    security_service = CybersecurityAgentService(db, current_user.company_id)
    result = security_service.detect_login_anomaly(ip, user_agent)
    
    return result

@router.post("/check/bot-traffic")
async def check_bot_traffic(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    security_service = CybersecurityAgentService(db, current_user.company_id)
    result = security_service.detect_bot_traffic()
    
    return result

@router.post("/check/data-leak")
async def check_data_leak(
    endpoint: str,
    data_size_mb: float,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    security_service = CybersecurityAgentService(db, current_user.company_id)
    result = security_service.detect_data_leak_risk(endpoint, data_size_mb)
    
    return result

@router.get("/audit-log")
async def get_audit_log(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    security_service = CybersecurityAgentService(db, current_user.company_id)
    log = security_service.get_audit_log(limit)
    
    return {"audit_log": log}

@router.get("/infra-health")
async def get_infra_health(
    cpu: float = 50,
    ram: float = 60,
    errors: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    security_service = CybersecurityAgentService(db, current_user.company_id)
    result = security_service.calculate_infra_health(cpu, ram, errors)
    
    return result
