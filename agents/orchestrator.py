"""
Orchestrator: routes user requests to the correct agent(s),
handles multi-agent pipelines, and aggregates responses.

Pipeline example:
  User query → input guardrail → agent selection → agent run → output guardrail → response
"""

from __future__ import annotations

import asyncio
from typing import Any

import anthropic
import structlog

from agents.financial_analysis_agent import FinancialAnalysisAgent
from agents.risk_assessment_agent import RiskAssessmentAgent
from agents.portfolio_agent import PortfolioAgent
from agents.fraud_detection_agent import FraudDetectionAgent
from agents.compliance_agent import ComplianceAgent
from guardrails.input_guardrails import InputGuardrails
from models.schemas import AgentResponse

log = structlog.get_logger()

INTENT_KEYWORDS: dict[str, list[str]] = {
    "financial_analysis": ["analyze", "stock", "market", "revenue", "earnings", "financial", "ticker", "price"],
    "risk_assessment":    ["risk", "volatility", "exposure", "hedge", "downside", "beta"],
    "portfolio":          ["portfolio", "allocate", "diversify", "rebalance", "invest", "capital"],
    "fraud_detection":    ["fraud", "suspicious", "transaction", "flagged", "anomaly", "scam"],
    "compliance":         ["compliance", "regulation", "sebi", "rbi", "kyc", "aml", "pmla", "legal"],
}


class Orchestrator:
    """Central router and pipeline manager for the FinTech multi-agent system."""

    def __init__(self, api_key: str, model: str = "claude-opus-4-6"):
        client = anthropic.Anthropic(api_key=api_key)
        kwargs = {"client": client, "model": model}

        self.agents = {
            "financial_analysis": FinancialAnalysisAgent(**kwargs),
            "risk_assessment":    RiskAssessmentAgent(**kwargs),
            "portfolio":          PortfolioAgent(**kwargs),
            "fraud_detection":    FraudDetectionAgent(**kwargs),
            "compliance":         ComplianceAgent(**kwargs),
        }
        self.input_guard = InputGuardrails()

    # ── Public API ─────────────────────────────────────────────────────────────

    async def route(self, query: str, context: dict[str, Any] | None = None) -> AgentResponse:
        """Auto-detect intent and route to the best agent."""
        guard = self.input_guard.validate(query)
        if not guard.passed:
            return AgentResponse(agent="orchestrator", success=False, output=guard.reason or "Blocked by guardrail.")

        agent_name = self._classify_intent(guard.sanitized_text or query)
        log.info("routing", intent=agent_name, query_preview=query[:80])
        return await self.agents[agent_name].run(guard.sanitized_text or query, context)

    async def run_pipeline(self, query: str, pipeline: list[str], context: dict[str, Any] | None = None) -> list[AgentResponse]:
        """Run a fixed ordered pipeline of agents, passing each output as context to the next."""
        guard = self.input_guard.validate(query)
        if not guard.passed:
            return [AgentResponse(agent="orchestrator", success=False, output=guard.reason or "Blocked.")]

        results: list[AgentResponse] = []
        current_context = context or {}
        current_input = guard.sanitized_text or query

        for agent_name in pipeline:
            agent = self.agents.get(agent_name)
            if not agent:
                log.warning("unknown_agent_in_pipeline", name=agent_name)
                continue
            resp = await agent.run(current_input, current_context)
            results.append(resp)
            # Feed output forward as context
            current_context[agent_name + "_output"] = resp.output
            current_input = resp.output  # next agent gets previous output as input

        return results

    async def run_parallel(self, query: str, agent_names: list[str], context: dict[str, Any] | None = None) -> list[AgentResponse]:
        """Run multiple agents in parallel on the same input."""
        guard = self.input_guard.validate(query)
        if not guard.passed:
            return [AgentResponse(agent="orchestrator", success=False, output=guard.reason or "Blocked.")]

        tasks = [
            self.agents[name].run(guard.sanitized_text or query, context)
            for name in agent_names
            if name in self.agents
        ]
        return list(await asyncio.gather(*tasks))

    # ── Internal ───────────────────────────────────────────────────────────────

    def _classify_intent(self, text: str) -> str:
        text_lower = text.lower()
        scores: dict[str, int] = {name: 0 for name in INTENT_KEYWORDS}
        for agent_name, keywords in INTENT_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    scores[agent_name] += 1
        best = max(scores, key=lambda k: scores[k])
        # Default to financial_analysis if no signal
        return best if scores[best] > 0 else "financial_analysis"
