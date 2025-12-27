from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class SubscriptionPlan(str, enum.Enum):
    FREE_TRIAL = "free_trial"
    START = "start"
    GROW = "grow"
    PRO = "pro"
    ENTERPRISE = "enterprise"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)
    
    subscription_plan = Column(String, default=SubscriptionPlan.FREE_TRIAL.value)
    trial_started_at = Column(DateTime, default=datetime.utcnow)
    subscription_started_at = Column(DateTime, nullable=True)
    
    preferred_language = Column(String, default="uz")
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    company = relationship("Company", back_populates="users")
    chat_messages = relationship("ChatMessage", back_populates="user")
