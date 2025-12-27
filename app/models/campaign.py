from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Campaign(Base):
    __tablename__ = "campaigns"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    name = Column(String, nullable=False)
    channel = Column(String, nullable=False)
    
    spend = Column(Float, default=0)
    revenue = Column(Float, default=0)
    clicks = Column(Integer, default=0)
    conversions = Column(Integer, default=0)
    
    cac = Column(Float, nullable=True)
    real_roi = Column(Float, nullable=True)
    status = Column(String, default="ACTIVE")
    
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    company = relationship("Company", back_populates="campaigns")
