# >> Fraud Detection API — receives claim data, returns fraud risk score.

from fastapi import APIRouter

from core.schemas.fraud import FraudRequest, FraudResponse
from core.engines.fraud_engine import FraudEngine

router = APIRouter()
engine = FraudEngine()


@router.post("/fraud/score", response_model=FraudResponse)
async def score_fraud(req: FraudRequest) -> FraudResponse:
    """Score a claim for fraud risk (0-100)."""
    return engine.predict(req)
