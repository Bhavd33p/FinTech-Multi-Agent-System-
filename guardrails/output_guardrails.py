"""
Output guardrails: validate agent responses before they reach the user.
Ensures financial disclaimer presence, detects hallucinated data patterns,
blocks toxic content, and enforces response quality standards.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import structlog

from models.schemas import GuardrailResult

log = structlog.get_logger()

REQUIRED_DISCLAIMER_AGENTS = {"financial_analysis", "risk_assessment", "portfolio"}
DISCLAIMER_PHRASE = "not financial advice"

# Suspiciously precise fabricated figures (e.g. "return of 94.731%")
HALLUCINATION_PATTERNS = [
    r"\b\d{2,3}\.\d{3,}%",                  # over-precise percentage
    r"guaranteed (return|profit|yield)",      # guarantees are illegal
    r"100%\s+(safe|risk.free|certain)",
    r"will (definitely|certainly|always) (rise|fall|increase|decrease)",
]

# Toxic / non-professional output
TOXIC_PATTERNS = [
    r"\b(idiot|stupid|dumb|fool|moron)\b",
    r"you should (kill|harm|hurt)",
]

MAX_OUTPUT_LENGTH = 16_000
MIN_OUTPUT_LENGTH = 10


@dataclass
class OutputGuardrails:

    def validate(self, output: str, input_text: str = "", agent_name: str = "unknown") -> GuardrailResult:
        """Validate agent output. Returns GuardrailResult."""

        # 1. Length bounds
        if len(output) < MIN_OUTPUT_LENGTH:
            return GuardrailResult(passed=False, reason="Output too short — likely an empty or failed response.")
        if len(output) > MAX_OUTPUT_LENGTH:
            log.warning("output_truncated", agent=agent_name, length=len(output))
            output = output[:MAX_OUTPUT_LENGTH] + "\n\n[Response truncated for safety]"

        # 2. Financial disclaimer check
        if agent_name in REQUIRED_DISCLAIMER_AGENTS:
            if DISCLAIMER_PHRASE not in output.lower():
                log.info("disclaimer_appended", agent=agent_name)
                output += (
                    "\n\n---\n⚠️ **Disclaimer:** This output is for informational purposes only and does "
                    "not constitute financial advice. Always consult a licensed financial advisor before "
                    "making investment decisions."
                )

        # 3. Hallucination / false certainty detection
        for pattern in HALLUCINATION_PATTERNS:
            if re.search(pattern, output, re.IGNORECASE):
                log.warning("hallucination_risk", agent=agent_name, pattern=pattern)
                # Flag but don't block — add a caution note
                output += (
                    "\n\n⚠️ **Caution:** This response contains language that may imply certainty. "
                    "All financial projections are estimates and carry inherent uncertainty."
                )
                break  # one note is enough

        # 4. Toxic content — hard block
        for pattern in TOXIC_PATTERNS:
            if re.search(pattern, output, re.IGNORECASE):
                log.error("toxic_output_blocked", agent=agent_name)
                return GuardrailResult(passed=False, reason="Output blocked: inappropriate content detected.")

        return GuardrailResult(passed=True, sanitized_text=output)
