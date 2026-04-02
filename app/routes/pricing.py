# >> Pricing Prediction API — receives vehicle + customer data, returns premium estimate.

from fastapi import APIRouter

from core.schemas.pricing import PricingRequest, PricingResponse
from core.engines.pricing_engine import PricingEngine

router = APIRouter()
engine = PricingEngine()


@router.post("/pricing/predict", response_model=PricingResponse)
async def predict_premium(req: PricingRequest) -> PricingResponse:
    """Predict insurance premium for a given vehicle + customer profile."""
    return engine.predict(req)
