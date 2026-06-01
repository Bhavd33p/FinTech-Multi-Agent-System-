from fastapi import APIRouter, Request
from models.schemas import AnalysisRequest, AgentResponse

router = APIRouter()

@router.post("/", response_model=AgentResponse)
async def analyze(req: AnalysisRequest, request: Request):
    orch = request.app.state.orchestrator
    query = f"Analyze {req.ticker} over {req.timeframe}. {'Include sentiment analysis.' if req.include_sentiment else ''}"
    return await orch.agents["financial_analysis"].run(query)
