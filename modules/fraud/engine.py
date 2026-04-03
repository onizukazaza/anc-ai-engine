# =============================================================================
# fraud/engine.py — Fraud Detection Engine
# =============================================================================
#
# วิเคราะห์ข้อมูล claim แล้วให้คะแนนความเสี่ยง (0-100)
#
# มี 2 โหมด:
#   1. ONNX model  → ถ้ามีไฟล์ .onnx (แม่นยำ, train มาจากข้อมูลจริง)
#   2. Rule-based  → ถ้ายังไม่มี model   (ใช้กฎง่ายๆ, ทำงานได้ทันที)
#
# Flow:
#   FraudRequest → มี model? → YES → ONNX inference
#                             → NO  → rule-based scoring
#                → FraudResponse
# =============================================================================

import structlog

from core.base import ABCEngine
from core.model_registry import registry
from modules.fraud.preprocessor import FraudPreprocessor
from modules.fraud.schema import FraudRequest, FraudResponse

logger = structlog.get_logger()

MODEL_NAME = "fraud_v1"


class FraudEngine(ABCEngine):

    def __init__(self) -> None:
        self._preprocessor = FraudPreprocessor()

    @property
    def name(self) -> str:
        return "fraud"

    # ── จุดเข้าหลัก ──────────────────────────────────────
    def predict(self, req: FraudRequest) -> FraudResponse:
        """ทำนาย fraud score — เลือก ONNX หรือ rules อัตโนมัติ."""
        model = registry.get(MODEL_NAME)
        if model is not None:
            return self._predict_onnx(model, req)
        return self._predict_rules(req)

    # ── โหมด 1: ONNX Model (เมื่อมี trained model) ──────
    def _predict_onnx(self, model, req: FraudRequest) -> FraudResponse:  # type: ignore[no-untyped-def]

        # Step 1: แปลง request เป็น numpy array
        features = self._preprocessor.transform(req)

        # Step 2: ยิง model
        input_name = model.get_inputs()[0].name
        result = model.run(None, {input_name: features})

        # Step 3: แปลงผลลัพธ์เป็น score 0-100
        score = float(result[0][0]) * 100
        score = max(0.0, min(100.0, score))

        # Step 4: สร้าง response
        return FraudResponse(
            claim_id=req.claim_id,
            score=round(score, 2),
            risk_level=_classify_risk(score),
            flags=_detect_flags(req),
            model_version="v1.0.0-onnx",
        )

    # ── โหมด 2: Rule-Based (ใช้ก่อนมี model) ────────────
    def _predict_rules(self, req: FraudRequest) -> FraudResponse:
        score = 0.0
        flags: list[str] = []

        # Rule 1: ซื้อแล้วเคลมเร็ว (< 14 วัน = น่าสงสัย)
        if req.days_since_policy_start < 14:
            score += 25
            flags.append("claim_too_soon_after_purchase")

        # Rule 2: เคลมกลางดึก (00:00 - 05:00 = ผิดปกติ)
        if 0 <= req.claim_hour <= 5:
            score += 15
            flags.append("late_night_claim")

        # Rule 3: เคลมบ่อย (>= 3 ครั้งใน 6 เดือน)
        if req.claims_last_6_months >= 3:
            score += 20
            flags.append("frequent_claims")

        # Rule 4: ค่าซ่อมสูงผิดปกติ
        if req.estimated_repair_cost > 0:
            ratio = req.claim_amount / req.estimated_repair_cost
            if ratio > 3.0:         # สูงกว่า benchmark 3 เท่า
                score += 25
                flags.append("repair_cost_anomaly")
            elif ratio > 2.0:       # สูงกว่า benchmark 2 เท่า
                score += 10
                flags.append("repair_cost_elevated")

        # Rule 5: เกิดเหตุที่จุดเดิมซ้ำ (>= 3 ครั้ง)
        if req.same_location_claims >= 3:
            score += 15
            flags.append("repeated_location")

        # สรุปผล (cap ที่ 100)
        score = min(100.0, score)

        return FraudResponse(
            claim_id=req.claim_id,
            score=round(score, 2),
            risk_level=_classify_risk(score),
            flags=flags,
            model_version="v0.1.0-rules",
        )

    def health(self) -> dict:
        model = registry.get(MODEL_NAME)
        return {
            "engine": self.name,
            "status": "ok",
            "mode": "onnx" if model else "rules",
        }


# ── Helper Functions ─────────────────────────────────────

def _classify_risk(score: float) -> str:
    """แปลงคะแนนเป็นระดับความเสี่ยง."""
    if score >= 70:
        return "high"       # 70-100 → ต้องสอบสวน
    if score >= 30:
        return "medium"     # 30-69  → ต้องตรวจสอบ
    return "low"            # 0-29   → ปกติ


def _detect_flags(req: FraudRequest) -> list[str]:
    """ตรวจ flag สำหรับ ONNX mode (ใช้ rule เดิม แต่ไม่คิด score)."""
    flags: list[str] = []
    if req.days_since_policy_start < 14:
        flags.append("claim_too_soon_after_purchase")
    if 0 <= req.claim_hour <= 5:
        flags.append("late_night_claim")
    if req.claims_last_6_months >= 3:
        flags.append("frequent_claims")
    if req.estimated_repair_cost > 0 and req.claim_amount / req.estimated_repair_cost > 3.0:
        flags.append("repair_cost_anomaly")
    if req.same_location_claims >= 3:
        flags.append("repeated_location")
    return flags
