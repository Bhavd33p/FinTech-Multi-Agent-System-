"""
Pydantic schemas shared across agents and API layer.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class GuardrailResult(BaseModel):
    passed: bool
    reason: str | None = None
    sanitized_text: str | None = None
    pii_types: list[str] = Field(default_factory=list)


class AgentResponse(BaseModel):
    agent: str
    success: bool
    output: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    elapsed_s: float = 0.0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    guardrail_flags: list[str] = Field(default_factory=list)


# ── Financial Analysis ────────────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    ticker: str = Field(..., description="Stock ticker or company name")
    timeframe: str = Field(default="1Y", description="Analysis timeframe, e.g. 1M, 6M, 1Y")
    include_sentiment: bool = True


class AnalysisResponse(AgentResponse):
    ticker: str = ""
    summary: str = ""
    key_metrics: dict[str, Any] = Field(default_factory=dict)


# ── Risk Assessment ───────────────────────────────────────────────────────────

class RiskRequest(BaseModel):
    asset_description: str
    portfolio_size_usd: float | None = None
    investor_profile: str = "moderate"


class RiskResponse(AgentResponse):
    risk_level: RiskLevel = RiskLevel.MEDIUM
    risk_score: float = 0.0          # 0–100
    factors: list[str] = Field(default_factory=list)


# ── Portfolio Optimization ────────────────────────────────────────────────────

class PortfolioRequest(BaseModel):
    assets: list[str] = Field(..., description="List of tickers or asset names")
    capital_usd: float
    risk_tolerance: str = Field(default="moderate", pattern="^(conservative|moderate|aggressive)$")
    horizon_years: int = Field(default=5, ge=1, le=30)


class PortfolioResponse(AgentResponse):
    allocation: dict[str, float] = Field(default_factory=dict)   # ticker -> % weight
    expected_return_pct: float | None = None
    sharpe_estimate: float | None = None


# ── Fraud Detection ───────────────────────────────────────────────────────────

class Transaction(BaseModel):
    transaction_id: str
    amount_usd: float
    merchant: str
    location: str
    timestamp: datetime
    user_id: str
    channel: str = "online"


class FraudRequest(BaseModel):
    transactions: list[Transaction]


class FraudResponse(AgentResponse):
    flagged: list[str] = Field(default_factory=list)   # transaction_ids
    fraud_scores: dict[str, float] = Field(default_factory=dict)
    recommended_actions: list[str] = Field(default_factory=list)


# ── Compliance ────────────────────────────────────────────────────────────────

class ComplianceRequest(BaseModel):
    document_text: str
    regulation_context: str = "RBI, SEBI, PMLA"
    jurisdiction: str = "India"


class ComplianceResponse(AgentResponse):
    compliant: bool = True
    violations: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
