"""
Fraud Detection Agent
Analyzes transaction batches for anomalies, velocity abuse,
geo-impossible patterns, and common UPI/NEFT fraud vectors.
"""

from __future__ import annotations

import json
from typing import Any

import structlog

from agents.base_agent import BaseAgent
from models.schemas import AgentResponse, Transaction

log = structlog.get_logger()

FRAUD_TOOL = [
    {
        "name": "flag_transactions",
        "description": "Return fraud assessment for each transaction.",
        "input_schema": {
            "type": "object",
            "properties": {
                "results": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "transaction_id": {"type": "string"},
                            "fraud_score":    {"type": "number", "description": "0 (clean) to 100 (certain fraud)"},
                            "is_flagged":     {"type": "boolean"},
                            "fraud_type":     {"type": "string", "description": "e.g. account_takeover, velocity_abuse, geo_impossible"},
                            "reason":         {"type": "string"},
                        },
                        "required": ["transaction_id", "fraud_score", "is_flagged"],
                    },
                },
                "recommended_actions": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["results"],
        },
    }
]

# Heuristic thresholds (rule-based pre-filter before Claude)
HIGH_AMOUNT_THRESHOLD = 100_000   # INR
VELOCITY_WINDOW_MINUTES = 5
MAX_TRANSACTIONS_IN_WINDOW = 3


class FraudDetectionAgent(BaseAgent):
    name = "fraud_detection"
    description = "Detects fraudulent transactions using heuristics + LLM reasoning."

    def system_prompt(self) -> str:
        return """You are a fraud analyst at a leading Indian digital payments company.
Analyze transaction data for signs of fraud relevant to the Indian market:
- UPI spoofing / QR code fraud
- Account takeover via OTP harvesting
- Mule account patterns
- Geo-impossible transactions (two locations within impossible time gap)
- Round-number velocity abuse (many small transactions to stay below ₹10k KYC limit)
- Merchant category mismatch

For each transaction use the flag_transactions tool.
Fraud score: 0-30 clean, 31-60 review, 61-100 block.
Be specific about fraud type when flagging.
"""

    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        guard = self._validate_input(user_input)
        if not guard.passed:
            return AgentResponse(agent=self.name, success=False, output=guard.reason or "Blocked.")

        safe_input = guard.sanitized_text or user_input

        # Run rule-based pre-filter if transactions are in context
        heuristic_flags = []
        if context and "transactions" in context:
            heuristic_flags = self._rule_based_prefilter(context["transactions"])

        enriched = safe_input
        if heuristic_flags:
            enriched += f"\n\nRule-based pre-flagged transaction IDs: {heuristic_flags}"

        messages = [{"role": "user", "content": enriched}]
        response, elapsed = self._timed_run(self._call_claude, messages, tools=FRAUD_TOOL)

        fraud_data: dict[str, Any] = {}
        narrative_parts: list[str] = []

        for block in response.content:
            if block.type == "tool_use" and block.name == "flag_transactions":
                fraud_data = block.input
                messages += [
                    {"role": "assistant", "content": response.content},
                    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": block.id, "content": "Flagging complete."}]},
                ]
                followup, e2 = self._timed_run(self._call_claude, messages)
                elapsed += e2
                narrative_parts.append(self._extract_text(followup))
            elif hasattr(block, "text"):
                narrative_parts.append(block.text)

        narrative = "\n".join(narrative_parts).strip()
        out_guard = self._validate_output(narrative, safe_input)

        results = fraud_data.get("results", [])
        flagged_ids = [r["transaction_id"] for r in results if r.get("is_flagged")]
        fraud_scores = {r["transaction_id"]: r["fraud_score"] for r in results}

        return AgentResponse(
            agent=self.name,
            success=True,
            output=out_guard.sanitized_text or narrative,
            metadata={
                "flagged": flagged_ids,
                "fraud_scores": fraud_scores,
                "recommended_actions": fraud_data.get("recommended_actions", []),
                "rule_pre_flags": heuristic_flags,
            },
            elapsed_s=elapsed,
        )

    def _rule_based_prefilter(self, transactions: list[dict]) -> list[str]:
        """Fast heuristic rules before sending to LLM."""
        flagged = []
        for txn in transactions:
            if txn.get("amount_usd", 0) * 83 > HIGH_AMOUNT_THRESHOLD:
                flagged.append(txn["transaction_id"])
        return flagged
