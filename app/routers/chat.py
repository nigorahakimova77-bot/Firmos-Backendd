from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import User, ChatMessage
from app.schemas.chat import ChatRequest, ChatResponse
from app.utils.auth import get_current_user
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse)
async def chat(
    chat_data: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    valid_agents = ["sales", "cashflow", "tax", "marketing", "compliance", "cybersecurity", "company_brain"]
    if chat_data.agent_type not in valid_agents:
        raise HTTPException(status_code=400, detail="Invalid agent type")
    
    chat_service = ChatService(db, current_user, current_user.company_id)
    response = chat_service.chat(
        agent_type=chat_data.agent_type,
        message=chat_data.message,
        lang=current_user.preferred_language
    )
    
    return ChatResponse(
        message=response["message"],
        agent_type=response["agent_type"],
        context=response.get("context")
    )

@router.get("/history/{agent_type}")
async def get_chat_history(
    agent_type: str,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    valid_agents = ["sales", "cashflow", "tax", "marketing", "compliance", "cybersecurity", "company_brain"]
    if agent_type not in valid_agents:
        raise HTTPException(status_code=400, detail="Invalid agent type")
    
    chat_service = ChatService(db, current_user, current_user.company_id)
    history = chat_service.get_chat_history_for_agent(agent_type, limit)
    
    return {"history": history}

@router.delete("/history/{agent_type}")
async def clear_chat_history(
    agent_type: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    valid_agents = ["sales", "cashflow", "tax", "marketing", "compliance", "cybersecurity", "company_brain"]
    if agent_type not in valid_agents:
        raise HTTPException(status_code=400, detail="Invalid agent type")
    
    db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id,
        ChatMessage.company_id == current_user.company_id,
        ChatMessage.agent_type == agent_type
    ).delete()
    db.commit()
    
    return {"message": "Chat history cleared"}
