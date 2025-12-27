from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class OrderSource(str, enum.Enum):
    TELEGRAM = "telegram"
    WEBSITE = "website"
    OTHER = "other"

class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    
    order_amount = Column(Float, nullable=False)
    prepayment_amount = Column(Float, default=0)
    order_source = Column(String, default=OrderSource.WEBSITE.value)
    status = Column(String, default=OrderStatus.PENDING.value)
    
    cost = Column(Float, default=0)
    revenue = Column(Float, default=0)
    refund_amount = Column(Float, default=0)
    
    risk_score = Column(Integer, nullable=True)
    risk_level = Column(String, nullable=True)
    risk_reasons = Column(String, nullable=True)
    
    ip_address = Column(String, nullable=True)
    
    order_time = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    company = relationship("Company", back_populates="orders")
    customer = relationship("Customer", back_populates="orders")
