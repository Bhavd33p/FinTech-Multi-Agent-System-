"""
Risk Assessment Agent
Evaluates investment risk across market, credit, liquidity, and regulatory dimensions.
Returns a structured risk score + factor breakdown.
"""

from __future__ import annotations

from typing import Any

import structlog

from agents.base_agent import BaseAgent
from models.schemas import AgentResponse, RiskLevel

log = structlog.get_logger()

RISK_TOOL = [
    {
        "name": "score_risk",
        "description": "Produce a structured risk assessment with a numeric score and categorized factors.",
        "input_schema": {
            "type": "object",
            "properties": {
                "overall_score":     {"type": "number", "description": "0 (no risk) to 100 (extreme risk)"},
                "risk_level":        {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                "market_risk":       {"type": "number", "description": "0-100"},
                "credit_risk":       {"type": "number", "description": "0-100"},
                "liquidity_risk":    {"type": "number", "description": "0-100"},
                "regulatory_risk":   {"type": "number", "description": "0-100"},
                "top_risk_factors":  {"type": "array", "items": {"type": "string"}, "maxItems": 5},
                "mitigants":         {"type": "array", "items": {"type": "string"}, "maxItems": 5},
            },
            "required": ["overall_score", "risk_level", "top_risk_factors"],
        },
    }
]


class RiskAssessmentAgent(BaseAgent):
    name = "risk_assessment"
    description = "Evaluates investment and operational risk with structured scoring."

    def system_prompt(self) -> str:
        return """You are a risk officer at a top-tier Indian fintech firm.
Assess investment and financial risks rigorously across four dimensions:
1. Market Risk – volatility, beta, macro sensitivity
2. Credit Risk – counterparty quality, default probability
3. Liquidity Risk – ease of exit, bid-ask spread, market depth
4. Regulatory Risk – RBI/SEBI compliance, policy changes, AML exposure

Use the score_risk tool to return a structured assessment.
Be conservative — it is better to over-flag risk than to miss it.
Always state: "This is not financial advice."
"""

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        guard = self._validate_input(user_input)
        if not guard.passed:
            return AgentResponse(agent=self.name, success=False, output=guard.reason or "Blocked.")

        safe_input = guard.sanitized_text or user_input

        # Enrich with context from prior agents if available
        enriched = safe_input
        if context and "financial_analysis_output" in context:
            enriched = f"Financial analysis context:\n{context['financial_analysis_output']}\n\nRisk query: {safe_input}"

        messages = [{"role": "user", "content": enriched}]
        response, elapsed = self._timed_run(self._call_claude, messages, tools=RISK_TOOL)

        risk_data: dict[str, Any] = {}
        narrative_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name == "score_risk":
                risk_data = block.input
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id, "content": "Risk scored."}]},
                ]
                followup, e2 = self._timed_run(self._call_claude, messages)
                elapsed += e2
                narrative_parts.append(self._extract_text(followup))
            elif hasattr(block, "text"):
                narrative_parts.append(block.text)

        narrative = "\n".join(narrative_parts).strip()
        out_guard = self._validate_output(narrative, safe_input)

        return AgentResponse(
            agent=self.name,
            success=True,
            output=out_guard.sanitized_text or narrative,
            metadata={
                "risk_score": risk_data.get("overall_score", 0),
                "risk_level": risk_data.get("risk_level", RiskLevel.MEDIUM),
                "breakdown": {k: risk_data.get(k) for k in ["market_risk", "credit_risk", "liquidity_risk", "regulatory_risk"]},
                "factors": risk_data.get("top_risk_factors", []),
                "mitigants": risk_data.get("mitigants", []),
            },
            elapsed_s=elapsed,
        )
