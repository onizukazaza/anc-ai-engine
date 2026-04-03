# =============================================================================
# pricing/routes.py — Premium Pricing API
# =============================================================================
#
# POST /api/v1/pricing/predict
#   รับข้อมูลรถ + ลูกค้า → คืนเบี้ยประกันที่ทำนายได้
#
# Flow:
#   request JSON → PricingRequest (validate) → PricingEngine → PricingResponse
# =============================================================================

from fastapi import APIRouter

from modules.pricing.engine import PricingEngine
from modules.pricing.schema import PricingRequest, PricingResponse

router = APIRouter(prefix="/pricing", tags=["pricing"])
engine = PricingEngine()


@router.post("/predict", response_model=PricingResponse)
async def predict_premium(req: PricingRequest) -> PricingResponse:
    """รับข้อมูลรถ + ลูกค้า → ทำนายเบี้ยประกัน."""
    return engine.predict(req)
