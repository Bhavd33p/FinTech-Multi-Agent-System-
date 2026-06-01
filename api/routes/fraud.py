from fastapi import APIRouter, Request
from models.schemas import FraudRequest, AgentResponse
import json

router = APIRouter()

@router.post("/", response_model=AgentResponse)
async def detect_fraud(req: FraudRequest, request: Request):
    orch = request.app.state.orchestrator
    txn_summary = json.dumps([t.model_dump(mode="json") for t in req.transactions], indent=2)
    query = f"Analyze these transactions for fraud:\n{txn_summary}"
    context = {"transactions": [t.model_dump() for t in req.transactions]}
    return await orch.agents["fraud_detection"].run(query, context)
