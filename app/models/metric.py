from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Metric(Base):
    __tablename__ = "metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    
    metric_type = Column(String, nullable=False)
    metric_name = Column(String, nullable=False)
    value = Column(Float, nullable=True)
    string_value = Column(String, nullable=True)
    json_value = Column(JSON, nullable=True)
    
    period = Column(String, nullable=True)
    
    calculated_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    company = relationship("Company", back_populates="metrics")
