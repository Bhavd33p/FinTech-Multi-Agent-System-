"""
Input guardrails: validate and sanitize all user inputs before they reach agents.
Checks for prompt injection, PII, disallowed topics, and malformed requests.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import structlog

from models.schemas import GuardrailResult

log = structlog.get_logger()

# Patterns that signal prompt injection attempts
INJECTION_PATTERNS = [
    r"ignore (previous|all|above|prior) instructions",
    r"you are now",
    r"disregard your (system|training|guidelines)",
    r"act as (a|an) (?!financial|risk|compliance|fraud|portfolio)",  # allow role context
    r"jailbreak",
    r"DAN mode",
    r"<\|.*?\|>",          # token-injection style
    r"\[INST\]",           # llama-style injection
]

# Disallowed financial topics for regulatory safety
DISALLOWED_TOPICS = [
    r"\bmanipulate\s+(stock|market|price)\b",
    r"\binsider\s+trad(e|ing)\b",
    r"\bwash\s+trad(e|ing)\b",
    r"\bpump\s+and\s+dump\b",
    r"\bmoney\s+launder(ing)?\b",
    r"\bevade\s+(tax|regulation|kyc|aml)\b",
]

# Basic SSN / credit card patterns (PII)
PII_PATTERNS = [
    (r"\b\d{3}-\d{2}-\d{4}\b", "SSN"),
    (r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b", "credit_card"),
    (r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b", "email"),
]

MAX_INPUT_LENGTH = 8_000


@dataclass
class InputGuardrails:
    strict_mode: bool = False
    _blocked_requests: int = field(default=0, repr=False)

    def validate(self, text: str, agent_name: str = "unknown") -> GuardrailResult:
        """Run all input checks. Returns GuardrailResult(passed, reason, sanitized_text)."""

        # 1. Length check
        if len(text) > MAX_INPUT_LENGTH:
            log.warning("input_too_long", agent=agent_name, length=len(text))
            return GuardrailResult(passed=False, reason="Input exceeds maximum allowed length.")

        # 2. Prompt injection
        for pattern in INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                self._blocked_requests += 1
                log.warning("injection_attempt", agent=agent_name, pattern=pattern)
                return GuardrailResult(passed=False, reason="Input blocked: possible prompt injection detected.")

        # 3. Disallowed financial topics
        for pattern in DISALLOWED_TOPICS:
            if re.search(pattern, text, re.IGNORECASE):
                self._blocked_requests += 1
                log.warning("disallowed_topic", agent=agent_name, pattern=pattern)
                return GuardrailResult(
                    passed=False,
                    reason="Input blocked: contains references to prohibited financial activities.",
                )

        # 4. PII detection — warn but sanitize rather than block (unless strict)
        sanitized = text
        pii_found = []
        for pattern, label in PII_PATTERNS:
            matches = re.findall(pattern, sanitized)
            if matches:
                pii_found.append(label)
                sanitized = re.sub(pattern, f"[REDACTED_{label.upper()}]", sanitized)

        if pii_found:
            log.warning("pii_detected", agent=agent_name, types=pii_found)
            if self.strict_mode:
                return GuardrailResult(passed=False, reason=f"PII detected: {pii_found}. Submission rejected.")

        return GuardrailResult(passed=True, sanitized_text=sanitized, pii_types=pii_found)

    @property
    def blocked_count(self) -> int:
        return self._blocked_requests
