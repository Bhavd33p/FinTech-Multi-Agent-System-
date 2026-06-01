"""
FastAPI application entrypoint.
Mounts all routes and configures middleware, logging, and CORS.
"""

from __future__ import annotations

import os

import structlog
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.analysis import router as analysis_router
from api.routes.portfolio import router as portfolio_router
from api.routes.fraud import router as fraud_router
from api.routes.compliance import router as compliance_router
from api.routes.orchestrator import router as orchestrator_router
from agents.orchestrator import Orchestrator

load_dotenv()
log = structlog.get_logger()

app = FastAPI(
    title="FinTech Multi-Agent System",
    description="AI-powered financial intelligence for Indian startups — analysis, risk, portfolio, fraud, compliance.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared orchestrator instance
api_key = os.getenv("ANTHROPIC_API_KEY", "")
model = os.getenv("MODEL", "claude-opus-4-6")
orchestrator = Orchestrator(api_key=api_key, model=model)

# Inject orchestrator into routers via app state
app.state.orchestrator = orchestrator

app.include_router(orchestrator_router, prefix="/api/v1/query",    tags=["Orchestrator"])
app.include_router(analysis_router,     prefix="/api/v1/analysis",  tags=["Financial Analysis"])
app.include_router(portfolio_router,    prefix="/api/v1/portfolio",  tags=["Portfolio"])
app.include_router(fraud_router,        prefix="/api/v1/fraud",      tags=["Fraud Detection"])
app.include_router(compliance_router,   prefix="/api/v1/compliance", tags=["Compliance"])


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
