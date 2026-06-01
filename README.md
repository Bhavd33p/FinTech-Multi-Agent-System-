# 🏦 FinTech Multi-Agent System

> **AI-powered financial intelligence for Indian startups** — built on Anthropic's Claude SDK with production-grade guardrails.

Every Indian fintech startup needs the same 5 capabilities: market intelligence, risk scoring, portfolio advice, fraud detection, and compliance. This system delivers all five through autonomous AI agents that work standalone or as a pipeline — deployed in minutes, extensible by design.

---

## Architecture

```
User Request
     │
     ▼
┌─────────────────────────────────────────────────┐
│              Input Guardrails                   │
│  • Prompt injection detection                   │
│  • PII redaction (SSN, credit card, email)      │
│  • Disallowed topic blocking (market manip etc) │
│  • Length validation                            │
└─────────────────────┬───────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│                 Orchestrator                    │
│  • Intent classification (keyword scoring)      │
│  • Single-agent routing                         │
│  • Multi-agent pipeline (sequential)            │
│  • Parallel agent execution                     │
└──────┬──────┬──────┬──────┬──────┬──────────────┘
       │      │      │      │      │
       ▼      ▼      ▼      ▼      ▼
   📊 Fin  ⚠️ Risk  💼 Port 🔍 Fraud ⚖️ Compliance
  Analysis  Assess  Optim  Detect   Agent
  Agent     Agent   Agent  Agent
       │      │      │      │      │
       └──────┴──────┴──────┴──────┘
                      │
                      ▼
┌─────────────────────────────────────────────────┐
│              Output Guardrails                  │
│  • Financial disclaimer injection               │
│  • Hallucination / false certainty detection    │
│  • Toxic content blocking                       │
│  • Response length bounding                     │
└─────────────────────────────────────────────────┘
                      │
                      ▼
              Structured JSON Response
```

---

## Agents

| Agent | What it does | Claude Tools used |
|---|---|---|
| **Financial Analysis** | Stock/company analysis, metrics extraction | `extract_financial_metrics` |
| **Risk Assessment** | 4-dimension risk scoring (market/credit/liquidity/regulatory) | `score_risk` |
| **Portfolio Optimization** | Asset allocation for Indian investors (equity/debt/gold/international) | `suggest_allocation` |
| **Fraud Detection** | Transaction anomaly detection + rule-based pre-filter for UPI/NEFT fraud | `flag_transactions` |
| **Compliance** | RBI, SEBI, PMLA, FEMA, DPDP Act review | `compliance_check` |

---

## Guardrails

### Input
- Prompt injection patterns (15+ regex rules)
- Disallowed financial topics (insider trading, market manipulation, money laundering)
- PII detection and auto-redaction (SSN, credit card, email)
- Max input length (8,000 chars)

### Output
- Financial disclaimer auto-appended for advice-giving agents
- Hallucination detector (over-precise numbers, guaranteed returns)
- Toxic content hard block
- Response length bounds (10 – 16,000 chars)

---

## Quickstart

```bash
git clone https://github.com/Bhavd33p/FinTech-Multi-Agent-System-.git
cd FinTech-Multi-Agent-System-

python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env

uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000/docs` for the interactive API explorer.

---

## API Examples

### Smart routing (auto-detects intent)
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Content-Type: application/json" \
  -d '{"query": "Analyze HDFC Bank stock for Q4 FY25"}'
```

### Sequential pipeline (analysis → risk → portfolio)
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Should I invest ₹50 lakhs in Nifty 50 index funds?",
    "pipeline": ["financial_analysis", "risk_assessment", "portfolio"]
  }'
```

### Fraud detection
```bash
curl -X POST http://localhost:8000/api/v1/fraud/ \
  -H "Content-Type: application/json" \
  -d '{
    "transactions": [{
      "transaction_id": "TXN001",
      "amount_usd": 1500,
      "merchant": "Unknown_Merchant",
      "location": "Lagos, Nigeria",
      "timestamp": "2025-06-01T03:22:00Z",
      "user_id": "USER123",
      "channel": "online"
    }]
  }'
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## 10-Day Feature Commit Plan

See [COMMIT_PLAN.md](COMMIT_PLAN.md) for the full daily roadmap.

---

## Tech Stack

- **LLM:** Anthropic Claude (claude-opus-4-6)
- **Agent SDK:** `anthropic` Python SDK with tool use
- **API:** FastAPI + Uvicorn
- **Validation:** Pydantic v2
- **Retry logic:** Tenacity
- **Logging:** Structlog
- **Tests:** Pytest

---

## Regulatory Coverage (India)

- Prevention of Money Laundering Act (PMLA) 2002
- SEBI LODR / Insider Trading / ICDR Regulations
- RBI KYC Master Direction & Payment Aggregator Guidelines
- FEMA 1999 (cross-border transactions)
- Digital Personal Data Protection (DPDP) Act 2023

---

*Built by Bhavdeep Singh — open for collaboration and PRs.*
