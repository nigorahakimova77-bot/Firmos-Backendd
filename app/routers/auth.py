from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.database import get_db
from app.models import User, Company
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token
from app.utils.auth import verify_password, get_password_hash, create_access_token, get_current_user, get_trial_days_left

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup", response_model=Token)
async def signup(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    company = Company(
        name=user_data.company_name,
        current_balance=50000000,
        monthly_income_6m=[40000000, 42000000, 38000000, 45000000, 41000000, 43000000],
        monthly_expense_6m=[35000000, 38000000, 36000000, 40000000, 37000000, 39000000]
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    
    user = User(
        email=user_data.email,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name,
        company_id=company.id,
        subscription_plan="free_trial",
        trial_started_at=datetime.utcnow(),
        preferred_language=user_data.preferred_language
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            company_id=user.company_id,
            company_name=company.name,
            subscription_plan=user.subscription_plan,
            trial_started_at=user.trial_started_at,
            trial_days_left=get_trial_days_left(user),
            preferred_language=user.preferred_language,
            is_active=user.is_active,
            created_at=user.created_at
        )
    )

@router.post("/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == user_data.email).first()
    if not user or not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    company = db.query(Company).filter(Company.id == user.company_id).first()
    
    access_token = create_access_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            company_id=user.company_id,
            company_name=company.name if company else None,
            subscription_plan=user.subscription_plan,
            trial_started_at=user.trial_started_at,
            trial_days_left=get_trial_days_left(user),
            preferred_language=user.preferred_language,
            is_active=user.is_active,
            created_at=user.created_at
        )
    )

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    company = db.query(Company).filter(Company.id == current_user.company_id).first()
    
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        company_id=current_user.company_id,
        company_name=company.name if company else None,
        subscription_plan=current_user.subscription_plan,
        trial_started_at=current_user.trial_started_at,
        trial_days_left=get_trial_days_left(current_user),
        preferred_language=current_user.preferred_language,
        is_active=current_user.is_active,
        created_at=current_user.created_at
    )

@router.put("/language")
async def update_language(language: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if language not in ["uz", "ru"]:
        raise HTTPException(status_code=400, detail="Invalid language")
    
    current_user.preferred_language = language
    db.commit()
    
    return {"message": "Language updated", "language": language}

@router.put("/subscription")
async def update_subscription(plan: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    valid_plans = ["free_trial", "start", "grow", "pro", "enterprise"]
    if plan not in valid_plans:
        raise HTTPException(status_code=400, detail="Invalid plan")
    
    current_user.subscription_plan = plan
    if plan != "free_trial":
        current_user.subscription_started_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Subscription updated", "plan": plan}
