from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, Alert
from app.utils.auth import get_current_user
from app.services.company_brain import CompanyBrainService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/")
async def get_main_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.get_dashboard_data()

@router.get("/alerts")
async def get_alerts(
    skip: int = 0,
    limit: int = 50,
    severity: str = None,
    agent_type: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Alert).filter(Alert.company_id == current_user.company_id)
    
    if severity:
        query = query.filter(Alert.severity == severity)
    if agent_type:
        query = query.filter(Alert.agent_type == agent_type)
    
    alerts = query.order_by(Alert.generated_at.desc()).offset(skip).limit(limit).all()
    
    return {
        "alerts": [
            {
                "id": a.id,
                "agent_type": a.agent_type,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "title": a.title,
                "message": a.message,
                "recommendation": a.recommendation,
                "money_impact": a.money_impact,
                "is_read": a.is_read,
                "is_resolved": a.is_resolved,
                "generated_at": a.generated_at.isoformat() if a.generated_at else None
            }
            for a in alerts
        ]
    }

@router.put("/alerts/{alert_id}/read")
async def mark_alert_read(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.company_id == current_user.company_id
    ).first()
    
    if alert:
        alert.is_read = 1
        db.commit()
    
    return {"message": "Alert marked as read"}

@router.put("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    alert = db.query(Alert).filter(
        Alert.id == alert_id,
        Alert.company_id == current_user.company_id
    ).first()
    
    if alert:
        alert.is_resolved = 1
        db.commit()
    
    return {"message": "Alert resolved"}

@router.get("/summary")
async def get_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    service = CompanyBrainService(db, current_user.company_id)
    return service.get_one_screen_summary()
