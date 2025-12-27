from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class SecurityEvent(Base):
    __tablename__ = "security_events"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    event_type = Column(String, nullable=False)
    severity = Column(String, default="MEDIUM")
    
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    endpoint = Column(String, nullable=True)
    
    requests_per_min = Column(Integer, default=0)
    unique_ips = Column(Integer, default=0)
    data_size_mb = Column(Float, default=0)
    
    confidence = Column(Float, default=0)
    money_impact = Column(Float, default=0)
    
    evidence = Column(JSON, default=dict)
    
    is_resolved = Column(Integer, default=0)
    
    event_time = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="security_events")
