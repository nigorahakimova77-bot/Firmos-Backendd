from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.models.user import User

security = HTTPBearer(auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if "sub" in to_encode:
        to_encode["sub"] = str(to_encode["sub"])
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token = None
    
    # Try to get token from query string first (for CORS-friendly requests)
    query_token = request.query_params.get("_token")
    if query_token:
        token = query_token
    
    # Try X-Auth-Token header
    if not token:
        x_auth_token = request.headers.get("X-Auth-Token")
        if x_auth_token and x_auth_token.startswith("Bearer "):
            token = x_auth_token[7:]
    
    # Try standard Bearer auth
    if not token and credentials:
        token = credentials.credentials
    
    if not token:
        raise credentials_exception
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception
    
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

def get_trial_days_left(user: User) -> int:
    if user.subscription_plan != "free_trial":
        return 0
    if user.trial_started_at is None:
        return 7
    days_passed = (datetime.utcnow() - user.trial_started_at).days
    return max(0, 7 - days_passed)

def is_feature_available(user: User, feature: str) -> bool:
    plan = user.subscription_plan
    
    trial_days = get_trial_days_left(user)
    if plan == "free_trial" and trial_days <= 0:
        return False
    
    features_by_plan = {
        "free_trial": ["sales", "cashflow", "marketing", "company_brain_basic"],
        "start": ["sales", "cashflow", "marketing", "company_brain_basic"],
        "grow": ["sales", "cashflow", "marketing", "tax", "compliance", "company_brain"],
        "pro": ["sales", "cashflow", "marketing", "tax", "compliance", "cybersecurity", "company_brain", "investor_mode"],
        "enterprise": ["all"]
    }
    
    allowed = features_by_plan.get(plan, [])
    return "all" in allowed or feature in allowed
