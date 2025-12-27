from sqlalchemy import Column, Integer, String, DateTime, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base

class Company(Base):
    __tablename__ = "companies"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    
    current_balance = Column(Float, default=0)
    monthly_income_6m = Column(JSON, default=list)
    monthly_expense_6m = Column(JSON, default=list)
    
    min_safe_score = Column(Integer, default=60)
    high_risk_threshold = Column(Integer, default=40)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    users = relationship("User", back_populates="company")
    orders = relationship("Order", back_populates="company")
    expenses = relationship("Expense", back_populates="company")
    alerts = relationship("Alert", back_populates="company")
    campaigns = relationship("Campaign", back_populates="company")
    compliance_items = relationship("ComplianceItem", back_populates="company")
    security_events = relationship("SecurityEvent", back_populates="company")
    customers = relationship("Customer", back_populates="company")
    metrics = relationship("Metric", back_populates="company")
