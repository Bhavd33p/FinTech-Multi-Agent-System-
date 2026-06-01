"""
Compliance Agent
Reviews documents, transactions, and business processes against
Indian financial regulations: RBI, SEBI, PMLA, FEMA, IT Act.
"""

from __future__ import annotations

from typing import Any

import structlog

from agents.base_agent import BaseAgent
from models.schemas import AgentResponse

log = structlog.get_logger()

COMPLIANCE_TOOL = [
    {
        "name": "compliance_check",
        "description": "Return a structured compliance assessment.",
        "input_schema": {
            "type": "object",
            "properties": {
                "overall_compliant": {"type": "boolean"},
                "violations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "regulation":  {"type": "string", "description": "e.g. PMLA Section 12, SEBI LODR Regulation 23"},
                            "description": {"type": "string"},
                            "severity":    {"type": "string", "enum": ["minor", "major", "critical"]},
                        },
                        "required": ["regulation", "description", "severity"],
                    },
                },
                "recommendations": {"type": "array", "items": {"type": "string"}},
                "kyc_aml_status":   {"type": "string", "enum": ["clear", "review_required", "blocked"]},
            },
            "required": ["overall_compliant", "violations", "recommendations"],
        },
    }
]


class ComplianceAgent(BaseAgent):
    name = "compliance"
    description = "Reviews content for compliance with Indian financial regulations."

    def system_prompt(self) -> str:
        return """You are a senior compliance officer at a Category-I Merchant Banker registered with SEBI.

Review documents and transactions against:
- **PMLA 2002** (Prevention of Money Laundering Act) — KYC, STR/CTR thresholds, beneficial ownership
- **SEBI regulations** — LODR, Takeover Code, Insider Trading Prohibition, ICDR
- **RBI guidelines** — KYC Master Direction, Payment Aggregator guidelines, FEMA
- **IT Act 2000 / DPDP Act 2023** — data localization, consent requirements
- **FEMA 1999** — cross-border transaction rules, ODI/FDI limits

Use the compliance_check tool for structured output.
Flag even minor violations — the cost of non-compliance in Indian fintech is high (RBI licence risk, SEBI penalties).
Never advise illegal structuring of transactions.
"""

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        guard = self._validate_input(user_input)
        if not guard.passed:
            return AgentResponse(agent=self.name, success=False, output=guard.reason or "Blocked.")

        safe_input = guard.sanitized_text or user_input
        messages = [{"role": "user", "content": safe_input}]
        response, elapsed = self._timed_run(self._call_claude, messages, tools=COMPLIANCE_TOOL)

        compliance_data: dict[str, Any] = {}
        narrative_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name == "compliance_check":
                compliance_data = block.input
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id, "content": "Check complete."}]},
                ]
                followup, e2 = self._timed_run(self._call_claude, messages)
                elapsed += e2
                narrative_parts.append(self._extract_text(followup))
            elif hasattr(block, "text"):
                narrative_parts.append(block.text)

        narrative = "\n".join(narrative_parts).strip()
        out_guard = self._validate_output(narrative, safe_input)

        violations = compliance_data.get("violations", [])
        has_critical = any(v.get("severity") == "critical" for v in violations)

        return AgentResponse(
            agent=self.name,
            success=True,
            output=out_guard.sanitized_text or narrative,
            metadata={
                "compliant": compliance_data.get("overall_compliant", True),
                "violations": violations,
                "recommendations": compliance_data.get("recommendations", []),
                "kyc_aml_status": compliance_data.get("kyc_aml_status", "clear"),
                "has_critical_violations": has_critical,
            },
            elapsed_s=elapsed,
        )
