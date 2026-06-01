"""Unit tests for orchestrator intent classification (no API calls)."""
import pytest
from agents.orchestrator import Orchestrator


class MockOrchestrator(Orchestrator):
    """Override __init__ to skip API client creation."""
    def __init__(self):
        self.agents = {}
        from guardrails.input_guardrails import InputGuardrails
        self.input_guard = InputGuardrails()

    def _classify_intent(self, text):
        return super()._classify_intent(text)


@pytest.fixture
def orch():
    return MockOrchestrator()


def test_routes_to_fraud(orch):
    assert orch._classify_intent("Check these transactions for fraud") == "fraud_detection"

def test_routes_to_risk(orch):
    assert orch._classify_intent("What is the risk exposure of my Nifty position?") == "risk_assessment"

def test_routes_to_portfolio(orch):
    assert orch._classify_intent("Help me diversify and rebalance my portfolio") == "portfolio"

def test_routes_to_compliance(orch):
    assert orch._classify_intent("Is this transaction KYC compliant under PMLA?") == "compliance"

def test_routes_to_analysis(orch):
    assert orch._classify_intent("Analyze Infosys earnings for Q3") == "financial_analysis"
