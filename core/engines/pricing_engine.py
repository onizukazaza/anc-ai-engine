# >> Pricing Prediction Engine — orchestrates preprocessing + prediction.
# Uses statistical fallback when ONNX model is not available.

import structlog

from core.schemas.pricing import PricingRequest, PricingResponse
from core.model_registry import registry
from core.preprocessors.pricing_preprocessor import PricingPreprocessor

logger = structlog.get_logger()

MODEL_NAME = "pricing_v1"
MODEL_VERSION = "v1.0.0"

# >> Baseline premiums by coverage type (THB) — ใช้เป็น fallback
BASELINE_PREMIUMS: dict[str, float] = {
    "type1": 18000.0,
    "type2plus": 12000.0,
    "type2": 10000.0,
    "type3plus": 8000.0,
    "type3": 6000.0,
    "cmi": 645.21,
}


class PricingEngine:

    def __init__(self) -> None:
        self._preprocessor = PricingPreprocessor()

    def predict(self, req: PricingRequest) -> PricingResponse:
        model = registry.get(MODEL_NAME)

        if model is not None:
            return self._predict_onnx(model, req)

        return self._predict_heuristic(req)

    def _predict_onnx(self, model, req: PricingRequest) -> PricingResponse:  # type: ignore[no-untyped-def]
        features = self._preprocessor.transform(req)
        input_name = model.get_inputs()[0].name
        result = model.run(None, {input_name: features})
        premium = float(result[0][0])

        return PricingResponse(
            predicted_premium=round(max(premium, 0), 2),
            confidence_low=round(premium * 0.85, 2),
            confidence_high=round(premium * 1.15, 2),
            factors={},
            model_version=MODEL_VERSION,
        )

    def _predict_heuristic(self, req: PricingRequest) -> PricingResponse:
        """Heuristic fallback — ใช้สูตร rule-based ก่อนมี model จริง."""
        base = BASELINE_PREMIUMS.get(req.coverage_type, 10000.0)
        factors: dict[str, float] = {}

        # >> Factor 1: อายุรถ (รถเก่าเบี้ยถูกลง)
        vehicle_age = 2026 - req.vehicle_year
        age_factor = 1.0 - (vehicle_age * 0.03)
        age_factor = max(0.5, min(1.2, age_factor))
        factors["vehicle_age"] = round(age_factor, 3)

        # >> Factor 2: ขนาดเครื่องยนต์
        cc_factor = 1.0
        if req.vehicle_cc > 2500:
            cc_factor = 1.3
        elif req.vehicle_cc > 1800:
            cc_factor = 1.15
        elif req.vehicle_cc < 1000:
            cc_factor = 0.85
        factors["engine_cc"] = cc_factor

        # >> Factor 3: อายุคนขับ (คนอายุน้อยเบี้ยแพงกว่า)
        driver_factor = 1.0
        if req.customer_age < 25:
            driver_factor = 1.4
        elif req.customer_age > 60:
            driver_factor = 1.15
        factors["driver_age"] = driver_factor

        # >> Factor 4: ประสบการณ์ขับ
        exp_factor = max(0.8, 1.0 - (req.driving_years * 0.02))
        factors["driving_experience"] = round(exp_factor, 3)

        # >> Factor 5: ประวัติเคลม
        claim_factor = 1.0 + (req.claims_history * 0.15)
        factors["claims_history"] = round(claim_factor, 3)

        # >> คำนวณเบี้ย
        premium = base * age_factor * cc_factor * driver_factor * exp_factor * claim_factor
        premium = round(max(premium, 500.0), 2)

        return PricingResponse(
            predicted_premium=premium,
            confidence_low=round(premium * 0.80, 2),
            confidence_high=round(premium * 1.20, 2),
            factors=factors,
            model_version="v0.1.0-heuristic",
        )
