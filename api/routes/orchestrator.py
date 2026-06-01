from fastapi import APIRouter, Request
from pydantic import BaseModel
from models.schemas import AgentResponse

router = APIRouter()

class QueryRequest(BaseModel):
    query: str
    pipeline: list[str] | None = None

@router.post("/", response_model=AgentResponse | list[AgentResponse])
async def smart_query(req: QueryRequest, request: Request):
    orch = request.app.state.orchestrator
    if req.pipeline:
        return await orch.run_pipeline(req.query, req.pipeline)
    return await orch.route(req.query)
