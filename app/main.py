from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.routers import (
    auth_router,
    orders_router,
    expenses_router,
    campaigns_router,
    compliance_router,
    security_router,
    agents_router,
    chat_router,
    dashboard_router
)

app = FastAPI(
    title="Firmos API",
    description="6 AI Agent Business Intelligence Platform",
    version="1.0.0"
)

# Disable CORS. Do not remove this for full-stack development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(orders_router)
app.include_router(expenses_router)
app.include_router(campaigns_router)
app.include_router(compliance_router)
app.include_router(security_router)
app.include_router(agents_router)
app.include_router(chat_router)
app.include_router(dashboard_router)

@app.on_event("startup")
async def startup():
    init_db()

@app.get("/healthz")
async def healthz():
    return {"status": "ok"}

@app.get("/")
async def root():
    return {
        "name": "Firmos API",
        "version": "1.0.0",
        "description": "6 AI Agent Business Intelligence Platform",
        "agents": [
            "Sales Agent",
            "Cashflow Brain",
            "Tax Optimizer",
            "Marketing Agent",
            "Compliance Agent",
            "Cybersecurity Agent",
            "Company Brain"
        ]
    }
