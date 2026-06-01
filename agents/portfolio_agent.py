"""
Portfolio Optimization Agent
Suggests asset allocations using Modern Portfolio Theory principles,
tailored for Indian investors (NSE/BSE, mutual funds, bonds, gold).
"""

from __future__ import annotations

from typing import Any

import structlog

from agents.base_agent import BaseAgent
from models.schemas import AgentResponse

log = structlog.get_logger()

PORTFOLIO_TOOL = [
    {
        "name": "suggest_allocation",
        "description": "Return a recommended portfolio allocation as asset → percentage weights.",
        "input_schema": {
            "type": "object",
            "properties": {
                "allocations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "asset":            {"type": "string"},
                            "weight_pct":       {"type": "number"},
                            "rationale":        {"type": "string"},
                            "expected_return":  {"type": "number", "description": "Annual % estimate"},
                        },
                        "required": ["asset", "weight_pct", "rationale"],
                    },
                },
                "expected_portfolio_return": {"type": "number"},
                "estimated_sharpe":          {"type": "number"},
                "rebalance_frequency":       {"type": "string", "enum": ["monthly", "quarterly", "annually"]},
            },
            "required": ["allocations", "rebalance_frequency"],
        },
    }
]


class PortfolioAgent(BaseAgent):
    name = "portfolio"
    description = "Recommends diversified portfolio allocations for Indian investors."

    def system_prompt(self) -> str:
        return """You are a SEBI-registered investment advisor (simulated) specializing in Indian market portfolios.

Build portfolios across:
- Indian equities (Nifty 50, mid-cap, small-cap via direct stocks or index funds)
- Debt instruments (G-Secs, corporate bonds, liquid funds)
- Gold (Sovereign Gold Bonds, Gold ETFs)
- International equities (Nasdaq FOF, US ETFs within LRS limits)
- REITs / InvITs for alternative income

Rules:
- Respect risk tolerance: conservative (<30% equity), moderate (30-60%), aggressive (>60%)
- Always diversify across at least 4 asset classes
- Flag tax implications (LTCG, STCG, indexation benefits)
- Use the suggest_allocation tool for structured output
- Always disclaim this is not personalized financial advice
"""

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        guard = self._validate_input(user_input)
        if not guard.passed:
            return AgentResponse(agent=self.name, success=False, output=guard.reason or "Blocked.")

        safe_input = guard.sanitized_text or user_input
        enriched = safe_input
        if context:
            risk_level = context.get("risk_assessment_output", "")
            if risk_level:
                enriched = f"Risk assessment from prior agent:\n{risk_level}\n\nPortfolio request: {safe_input}"

        messages = [{"role": "user", "content": enriched}]
        response, elapsed = self._timed_run(self._call_claude, messages, tools=PORTFOLIO_TOOL)

        allocation_data: dict[str, Any] = {}
        narrative_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name == "suggest_allocation":
                allocation_data = block.input
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id, "content": "Allocation suggested."}]},
                ]
                followup, e2 = self._timed_run(self._call_claude, messages)
                elapsed += e2
                narrative_parts.append(self._extract_text(followup))
            elif hasattr(block, "text"):
                narrative_parts.append(block.text)

        narrative = "\n".join(narrative_parts).strip()
        out_guard = self._validate_output(narrative, safe_input)

        alloc_dict = {
            a["asset"]: a["weight_pct"]
            for a in allocation_data.get("allocations", [])
        }

        return AgentResponse(
            agent=self.name,
            success=True,
            output=out_guard.sanitized_text or narrative,
            metadata={
                "allocation": alloc_dict,
                "expected_return_pct": allocation_data.get("expected_portfolio_return"),
                "sharpe_estimate": allocation_data.get("estimated_sharpe"),
                "rebalance": allocation_data.get("rebalance_frequency"),
            },
            elapsed_s=elapsed,
        )
