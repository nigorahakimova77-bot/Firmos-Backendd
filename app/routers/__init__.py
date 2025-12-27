from app.routers.auth import router as auth_router
from app.routers.orders import router as orders_router
from app.routers.expenses import router as expenses_router
from app.routers.campaigns import router as campaigns_router
from app.routers.compliance import router as compliance_router
from app.routers.security import router as security_router
from app.routers.agents import router as agents_router
from app.routers.chat import router as chat_router
from app.routers.dashboard import router as dashboard_router

__all__ = [
    "auth_router",
    "orders_router", 
    "expenses_router",
    "campaigns_router",
    "compliance_router",
    "security_router",
    "agents_router",
    "chat_router",
    "dashboard_router"
]
