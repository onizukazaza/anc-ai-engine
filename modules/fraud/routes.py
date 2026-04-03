# =============================================================================
# fraud/routes.py — Fraud Detection API
# =============================================================================
#
# POST /api/v1/fraud/score
#   รับข้อมูล claim → คืนคะแนนความเสี่ยง (0-100)
#
# Flow:
#   request JSON → FraudRequest (validate) → FraudEngine → FraudResponse
# =============================================================================

from fastapi import APIRouter

from modules.fraud.engine import FraudEngine
from modules.fraud.schema import FraudRequest, FraudResponse

router = APIRouter(prefix="/fraud", tags=["fraud"])
engine = FraudEngine()


@router.post("/score", response_model=FraudResponse)
async def score_fraud(req: FraudRequest) -> FraudResponse:
    """รับข้อมูล claim → วิเคราะห์ → คืนคะแนน fraud 0-100."""
    return engine.predict(req)
