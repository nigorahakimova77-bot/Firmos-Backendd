from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.database import get_db
from app.models import User, Campaign
from app.schemas.campaign import CampaignCreate, CampaignResponse
from app.utils.auth import get_current_user
from app.services.marketing_agent import MarketingAgentService

router = APIRouter(prefix="/campaigns", tags=["campaigns"])

@router.post("/", response_model=CampaignResponse)
async def create_campaign(
    campaign_data: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    campaign = Campaign(
        company_id=current_user.company_id,
        name=campaign_data.name,
        channel=campaign_data.channel,
        spend=campaign_data.spend,
        revenue=campaign_data.revenue,
        clicks=campaign_data.clicks,
        conversions=campaign_data.conversions,
        start_date=campaign_data.start_date,
        end_date=campaign_data.end_date
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    
    marketing_service = MarketingAgentService(db, current_user.company_id)
    marketing_service.calculate_real_roi()
    
    return campaign

@router.get("/", response_model=List[CampaignResponse])
async def get_campaigns(
    skip: int = 0,
    limit: int = 100,
    channel: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Campaign).filter(Campaign.company_id == current_user.company_id)
    
    if channel:
        query = query.filter(Campaign.channel == channel)
    
    campaigns = query.order_by(Campaign.created_at.desc()).offset(skip).limit(limit).all()
    
    return campaigns

@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    campaign = db.query(Campaign).filter(
        Campaign.id == campaign_id,
        Campaign.company_id == current_user.company_id
    ).first()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    return campaign

@router.put("/{campaign_id}")
async def update_campaign(
    campaign_id: int,
    campaign_data: CampaignCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    campaign = db.query(Campaign).filter(
        Campaign.id == campaign_id,
        Campaign.company_id == current_user.company_id
    ).first()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign.name = campaign_data.name
    campaign.channel = campaign_data.channel
    campaign.spend = campaign_data.spend
    campaign.revenue = campaign_data.revenue
    campaign.clicks = campaign_data.clicks
    campaign.conversions = campaign_data.conversions
    campaign.start_date = campaign_data.start_date
    campaign.end_date = campaign_data.end_date
    
    db.commit()
    
    marketing_service = MarketingAgentService(db, current_user.company_id)
    marketing_service.calculate_real_roi()
    
    return {"message": "Campaign updated"}

@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    campaign = db.query(Campaign).filter(
        Campaign.id == campaign_id,
        Campaign.company_id == current_user.company_id
    ).first()
    
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    db.delete(campaign)
    db.commit()
    
    return {"message": "Campaign deleted"}
