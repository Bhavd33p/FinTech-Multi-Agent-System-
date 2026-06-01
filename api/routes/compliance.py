from fastapi import APIRouter, Request
from models.schemas import ComplianceRequest, AgentResponse

router = APIRouter()

@router.post("/", response_model=AgentResponse)
async def check_compliance(req: ComplianceRequest, request: Request):
    orch = request.app.state.orchestrator
    query = (
        f"Review the following for compliance with {req.regulation_context} in {req.jurisdiction}:\n\n"
        f"{req.document_text}"
    )
    return await orch.agents["compliance"].run(query)
