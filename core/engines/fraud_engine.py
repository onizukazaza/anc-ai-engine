# >> Fraud Detection Engine — orchestrates preprocessing + prediction + postprocessing.
# Uses rule-based fallback when ONNX model is not available.

import structlog
import numpy as np

from core.schemas.fraud import FraudRequest, FraudResponse
from core.model_registry import registry
from core.preprocessors.fraud_preprocessor import FraudPreprocessor

logger = structlog.get_logger()

MODEL_NAME = "fraud_v1"
MODEL_VERSION = "v1.0.0-rules"


class FraudEngine:

    def __init__(self) -> None:
        self._preprocessor = FraudPreprocessor()

    def predict(self, req: FraudRequest) -> FraudResponse:
        model = registry.get(MODEL_NAME)

        if model is not None:
            return self._predict_onnx(model, req)

        # >> Fallback: rule-based scoring (ใช้ก่อนมี trained model)
        return self._predict_rules(req)

    def _predict_onnx(self, model, req: FraudRequest) -> FraudResponse:  # type: ignore[no-untyped-def]
        features = self._preprocessor.transform(req)
        input_name = model.get_inputs()[0].name
        result = model.run(None, {input_name: features})
        score = float(result[0][0]) * 100
        score = max(0.0, min(100.0, score))

        return FraudResponse(
            claim_id=req.claim_id,
            score=round(score, 2),
            risk_level=self._risk_level(score),
            flags=self._detect_flags(req),
            model_version=MODEL_VERSION,
        )

    def _predict_rules(self, req: FraudRequest) -> FraudResponse:
        """Rule-based fallback — ใช้ heuristics ก่อนมี ML model จริง."""
        score = 0.0
        flags: list[str] = []

        # >> Rule 1: ซื้อแล้วเคลมเร็ว
        if req.days_since_policy_start < 14:
            score += 25
            flags.append("claim_too_soon_after_purchase")

        # >> Rule 2: เคลมกลางดึก
        if req.claim_hour >= 0 and req.claim_hour <= 5:
            score += 15
            flags.append("late_night_claim")

        # >> Rule 3: เคลมบ่อย
        if req.claims_last_6_months >= 3:
            score += 20
            flags.append("frequent_claims")

        # >> Rule 4: ค่าซ่อมสูงผิดปกติ (>3x benchmark)
        if req.estimated_repair_cost > 0:
            ratio = req.claim_amount / req.estimated_repair_cost
            if ratio > 3.0:
                score += 25
                flags.append("repair_cost_anomaly")
            elif ratio > 2.0:
                score += 10
                flags.append("repair_cost_elevated")

        # >> Rule 5: สถานที่ซ้ำ
        if req.same_location_claims >= 3:
            score += 15
            flags.append("repeated_location")

        score = min(100.0, score)

        return FraudResponse(
            claim_id=req.claim_id,
            score=round(score, 2),
            risk_level=self._risk_level(score),
            flags=flags,
            model_version="v0.1.0-rules",
        )

    @staticmethod
    def _risk_level(score: float) -> str:
        if score >= 70:
            return "high"
        if score >= 30:
            return "medium"
        return "low"

    @staticmethod
    def _detect_flags(req: FraudRequest) -> list[str]:
        """Detect human-readable flags from raw features."""
        flags: list[str] = []
        if req.days_since_policy_start < 14:
            flags.append("claim_too_soon_after_purchase")
        if req.claim_hour >= 0 and req.claim_hour <= 5:
            flags.append("late_night_claim")
        if req.claims_last_6_months >= 3:
            flags.append("frequent_claims")
        if req.estimated_repair_cost > 0 and req.claim_amount / req.estimated_repair_cost > 3.0:
            flags.append("repair_cost_anomaly")
        if req.same_location_claims >= 3:
            flags.append("repeated_location")
        return flags
