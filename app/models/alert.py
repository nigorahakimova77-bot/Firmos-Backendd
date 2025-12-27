from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    agent_type = Column(String, nullable=False)
    alert_type = Column(String, nullable=False)
    severity = Column(String, default="MEDIUM")
    
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    recommendation = Column(String, nullable=True)
    
    score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    reasons = Column(JSON, default=list)
    evidence = Column(JSON, default=dict)
    
    money_impact = Column(Float, default=0)
    
    is_read = Column(Integer, default=0)
    is_resolved = Column(Integer, default=0)
    
    generated_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="alerts")
