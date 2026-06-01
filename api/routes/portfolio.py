from fastapi import APIRouter, Request
from models.schemas import PortfolioRequest, AgentResponse

router = APIRouter()

@router.post("/", response_model=AgentResponse)
async def optimize_portfolio(req: PortfolioRequest, request: Request):
    orch = request.app.state.orchestrator
    query = (
        f"Build an optimized portfolio for ₹{req.capital_usd:,.0f} capital "
        f"with {req.risk_tolerance} risk tolerance over {req.horizon_years} years. "
        f"Assets to consider: {', '.join(req.assets)}."
    )
    return await orch.agents["portfolio"].run(query)
