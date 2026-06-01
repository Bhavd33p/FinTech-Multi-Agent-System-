"""
Base agent class for all FinTech agents.
Provides shared Claude client, retry logic, structured logging, and guardrail hooks.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

import anthropic
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from guardrails.input_guardrails import InputGuardrails
from guardrails.output_guardrails import OutputGuardrails
from models.schemas import AgentResponse, GuardrailResult

log = structlog.get_logger()


class BaseAgent(ABC):
    """Abstract base for all FinTech multi-agents."""

    name: str = "base"
    description: str = ""

    def __init__(self, client: anthropic.Anthropic, model: str = "claude-opus-4-6", max_tokens: int = 4096):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens
        self.input_guard = InputGuardrails()
        self.output_guard = OutputGuardrails()
        self._call_count = 0

    @abstractmethod
    def system_prompt(self) -> str:
        """Return the agent's system prompt."""

    @abstractmethod
    async def run(self, user_input: str, context: dict[str, Any] | None = None) -> AgentResponse:
        """Execute the agent's primary task."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def _call_claude(self, messages: list[dict], tools: list[dict] | None = None) -> anthropic.types.Message:
        """Call Claude with retry logic."""
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": self.system_prompt(),
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools
        self._call_count += 1
        log.info("agent_call", agent=self.name, call_number=self._call_count)
        return self.client.messages.create(**kwargs)

    def _validate_input(self, user_input: str) -> GuardrailResult:
        return self.input_guard.validate(user_input, agent_name=self.name)

    def _validate_output(self, output: str, input_text: str) -> GuardrailResult:
        return self.output_guard.validate(output, input_text=input_text, agent_name=self.name)

    def _extract_text(self, message: anthropic.types.Message) -> str:
        return "".join(block.text for block in message.content if hasattr(block, "text"))

    def _timed_run(self, fn, *args, **kwargs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        elapsed = round(time.perf_counter() - start, 3)
        log.info("agent_run_complete", agent=self.name, elapsed_s=elapsed)
        return result, elapsed
