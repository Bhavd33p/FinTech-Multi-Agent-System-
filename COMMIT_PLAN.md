# 10-Day Feature Commit Plan

One production-ready feature per day. Each commit ships working code + tests.

---

## Day 1 — Project Scaffold + Core Framework ✅
**Branch:** `main`
**Commit:** `feat: initial scaffold — base agent, orchestrator, guardrails, FastAPI`

What ships:
- Project structure, requirements, `.env.example`
- `BaseAgent` with retry logic and guardrail hooks
- `InputGuardrails` + `OutputGuardrails`
- `Orchestrator` with intent routing and pipeline support
- All 5 agents (Financial Analysis, Risk, Portfolio, Fraud, Compliance)
- FastAPI app with all routes
- Pytest test suite for guardrails + routing

---

## Day 2 — Real-Time Market Data Integration
**Branch:** `feature/market-data`
**Commit:** `feat: integrate NSE/BSE live data via Yahoo Finance API`

What ships:
- `utils/market_data.py` — fetches live OHLCV data for NSE/BSE tickers
- Financial Analysis Agent enriched with real price data before LLM call
- New endpoint: `GET /api/v1/market/quote/{ticker}`
- Cache layer (TTL 60s) to avoid rate limits

---

## Day 3 — User Authentication + API Key Management
**Branch:** `feature/auth`
**Commit:** `feat: JWT auth + per-user API key vault`

What ships:
- `api/auth.py` — JWT token issuance and validation
- Per-user rate limiting (100 req/day free tier)
- API key table (SQLite via SQLModel)
- Auth middleware on all `/api/v1/*` routes
- `POST /api/v1/auth/register` and `POST /api/v1/auth/token`

---

## Day 4 — Async Job Queue for Long-Running Analysis
**Branch:** `feature/async-jobs`
**Commit:** `feat: async job queue with status polling for multi-agent pipelines`

What ships:
- `utils/job_queue.py` — in-memory async job queue (upgrade path to Redis)
- `POST /api/v1/jobs/` — submit pipeline job, returns `job_id`
- `GET /api/v1/jobs/{job_id}` — poll status (pending/running/complete/failed)
- Background task runner using FastAPI `BackgroundTasks`

---

## Day 5 — Portfolio Analytics Dashboard Data
**Branch:** `feature/portfolio-analytics`
**Commit:** `feat: portfolio performance tracking + benchmark comparison`

What ships:
- `agents/portfolio_tracker_agent.py` — tracks holdings over time
- P&L calculation vs Nifty 50 benchmark
- `GET /api/v1/portfolio/{user_id}/performance`
- Sharpe ratio, max drawdown, CAGR computed server-side

---

## Day 6 — Fraud Alert Webhooks + Risk Scoring Rules Engine
**Branch:** `feature/fraud-webhooks`
**Commit:** `feat: real-time fraud webhooks + configurable rules engine`

What ships:
- `utils/webhook_dispatcher.py` — POST alerts to configured URLs on fraud flag
- `data/fraud_rules.json` — configurable threshold rules (amount, velocity, geo)
- Rules engine runs before LLM call (saves tokens on obvious fraud)
- `POST /api/v1/fraud/configure-rules` for dynamic rule updates

---

## Day 7 — Compliance Report PDF Generation
**Branch:** `feature/compliance-reports`
**Commit:** `feat: auto-generate SEBI/RBI compliance PDF reports`

What ships:
- `utils/report_generator.py` — produces structured PDF via ReportLab
- Compliance Agent output → formatted PDF with violation table, recommendations
- `POST /api/v1/compliance/report` returns downloadable PDF
- Audit trail stored (timestamp, agent version, input hash)

---

## Day 8 — Multi-Tenant Support + Org-Level Config
**Branch:** `feature/multi-tenant`
**Commit:** `feat: multi-tenant architecture with org-level agent configuration`

What ships:
- `models/tenant.py` — org schema with config (model, guardrail settings, allowed agents)
- Tenant middleware — resolves org from API key header
- Per-org guardrail overrides (e.g., stricter PII mode for banks)
- `GET /api/v1/admin/tenants` (admin-only)

---

## Day 9 — Observability: Metrics + Tracing
**Branch:** `feature/observability`
**Commit:** `feat: Prometheus metrics + OpenTelemetry tracing`

What ships:
- `utils/metrics.py` — Prometheus counters/histograms for agent calls, latency, guardrail blocks
- `GET /metrics` endpoint for Prometheus scraping
- OpenTelemetry trace export (OTLP/Jaeger)
- Structured log enrichment with trace IDs
- Grafana dashboard JSON template

---

## Day 10 — Docker + CI/CD Pipeline
**Branch:** `feature/docker-cicd`
**Commit:** `feat: Dockerize app + GitHub Actions CI with test + lint gate`

What ships:
- `Dockerfile` (multi-stage, ~120MB image)
- `docker-compose.yml` (app + Redis for job queue)
- `.github/workflows/ci.yml` — lint (ruff), type-check (mypy), pytest on every PR
- `.github/workflows/deploy.yml` — deploy to Railway/Render on merge to `main`
- `DEPLOYMENT.md` — one-click deploy instructions

---

## Commit Message Convention

```
feat: add <feature>          # new capability
fix: resolve <bug>           # bug fix  
refactor: improve <area>     # code quality
test: add tests for <agent>  # test coverage
docs: update <section>       # documentation
chore: <dependency/config>   # maintenance
```

---

## How to use this plan

```bash
# Create today's branch
git checkout -b feature/market-data

# Do the work, then:
git add .
git commit -m "feat: integrate NSE/BSE live data via Yahoo Finance API"
git push origin feature/market-data

# Open PR → review → merge to main
```
