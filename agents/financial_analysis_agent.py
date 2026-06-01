"""
Financial Analysis Agent
Analyzes stocks, companies, and market trends.
Equipped with Claude tools for structured data extraction.
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from agents.base_agent import BaseAgent
from models.schemas import AgentResponse

log = structlog.get_logger()

TOOLS = [
    {
        "name": "extract_financial_metrics",
        "description": "Extract key financial metrics from analysis text into a structured format.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pe_ratio":       {"type": "number", "description": "Price-to-earnings ratio"},
                "revenue_growth": {"type": "number", "description": "YoY revenue growth %"},
                "profit_margin":  {"type": "number", "description": "Net profit margin %"},
                "debt_to_equity": {"type": "number", "description": "Debt-to-equity ratio"},
                "analyst_rating": {"type": "string", "enum": ["strong_buy", "buy", "hold", "sell", "strong_sell"]},
                "key_risks":      {"type": "array", "items": {"type": "string"}},
                "key_catalysts":  {"type": "array", "items": {"type": "string"}},
            },
            "required": ["analyst_rating", "key_risks", "key_catalysts"],
        },
    }
]


class FinancialAnalysisAgent(BaseAgent):
    name = "financial_analysis"
    description = "Analyzes financial data, market trends, and company fundamentals."

    def system_prompt(self) -> str:
        return """You are a senior financial analyst specializing in Indian and global markets.
Your role is to provide thorough, balanced analysis of stocks, companies, and financial trends.

Guidelines:
- Always cite data sources or note when data is estimated
- Highlight both bull and bear cases
- Flag regulatory or macro risks specific to Indian markets (RBI policy, SEBI regulations, FII flows)
- Use the extract_financial_metrics tool to return structured data alongside your narrative
- Never guarantee returns or use language implying certainty about future performance
- Always include: "This analysis is for informational purposes only and is not financial advice."
"""

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        guard = self._validate_input(user_input)
        if not guard.passed:
            return AgentResponse(agent=self.name, success=False, output=guard.reason or "Input blocked.")

        safe_input = guard.sanitized_text or user_input
        messages = [{"role": "user", "content": safe_input}]

        # First call — may invoke the extract_financial_metrics tool
        response, elapsed = self._timed_run(self._call_claude, messages, tools=TOOLS)

        metrics: dict[str, Any] = {}
        narrative_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name == "extract_financial_metrics":
                metrics = block.input
                # Return tool result and get final narrative
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id, "content": "Metrics extracted."}]},
                ]
                followup, elapsed2 = self._timed_run(self._call_claude, messages)
                elapsed += elapsed2
                narrative_parts.append(self._extract_text(followup))
            elif hasattr(block, "text"):
                narrative_parts.append(block.text)

        narrative = "\n".join(narrative_parts).strip()

        out_guard = self._validate_output(narrative, safe_input)
        final_output = out_guard.sanitized_text or narrative

        return AgentResponse(
            agent=self.name,
            success=True,
            output=final_output,
            metadata={"metrics": metrics, "pii_redacted": guard.pii_types},
            elapsed_s=elapsed,
        )
