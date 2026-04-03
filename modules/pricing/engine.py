# =============================================================================
# pricing/engine.py — Premium Pricing Engine
# =============================================================================
#
# คำนวณเบี้ยประกันจากข้อมูลรถ + คนขับ
#
# มี 2 โหมด (เหมือน fraud_engine):
#   1. ONNX model   → ถ้ามีไฟล์ .onnx (แม่นยำ, train จากข้อมูลจริง)
#   2. Heuristic    → ถ้ายังไม่มี model (ใช้ปัจจัย × baseline)
#
# ปัจจัยที่ใช้คำนวณ (Heuristic mode):
#   Factor 1: อายุรถ         → รถเก่า = เบี้ยลด
#   Factor 2: ขนาดเครื่อง    → cc สูง = เบี้ยเพิ่ม
#   Factor 3: อายุคนขับ      → อายุน้อย = เบี้ยเพิ่ม
#   Factor 4: ประสบการณ์ขับ   → ขับนาน = เบี้ยลด
#   Factor 5: ประวัติเคลม    → เคลมบ่อย = เบี้ยเพิ่ม
#
# สูตร: เบี้ย = baseline × factor1 × factor2 × ... × factor5
# =============================================================================

import structlog

from core.base import ABCEngine
from core.model_registry import registry
from modules.pricing.preprocessor import PricingPreprocessor
from modules.pricing.schema import PricingRequest, PricingResponse

logger = structlog.get_logger()

MODEL_NAME = "pricing_v1"

# ── Baseline Premiums (บาท) ──────────────────────────────
# เบี้ยเริ่มต้นตามประเภทความคุ้มครอง (ปรับด้วย factors)
BASELINE_PREMIUMS: dict[str, float] = {
    "type1": 18000.0,       # ชั้น 1       — คุ้มครองเต็ม
    "type2plus": 12000.0,   # ชั้น 2+      — คุ้มครองกลาง+
    "type2": 10000.0,       # ชั้น 2       — คุ้มครองกลาง
    "type3plus": 8000.0,    # ชั้น 3+      — คุ้มครองพื้นฐาน+
    "type3": 6000.0,        # ชั้น 3       — คุ้มครองพื้นฐาน
    "cmi": 645.21,          # พ.ร.บ.      — ตามกฎหมาย
}


class PricingEngine(ABCEngine):

    def __init__(self) -> None:
        self._preprocessor = PricingPreprocessor()

    @property
    def name(self) -> str:
        return "pricing"

    # ── จุดเข้าหลัก ──────────────────────────────────────
    def predict(self, req: PricingRequest) -> PricingResponse:
        """คำนวณเบี้ย — เลือก ONNX หรือ heuristic อัตโนมัติ."""
        model = registry.get(MODEL_NAME)
        if model is not None:
            return self._predict_onnx(model, req)
        return self._predict_heuristic(req)

    # ── โหมด 1: ONNX Model ──────────────────────────────
    def _predict_onnx(self, model, req: PricingRequest) -> PricingResponse:  # type: ignore[no-untyped-def]

        # Step 1: แปลง request เป็น numpy array
        features = self._preprocessor.transform(req)

        # Step 2: ยิง model
        input_name = model.get_inputs()[0].name
        result = model.run(None, {input_name: features})
        premium = float(result[0][0])

        # Step 3: สร้าง response (± 15% confidence)
        return PricingResponse(
            predicted_premium=round(max(premium, 0), 2),
            confidence_low=round(premium * 0.85, 2),
            confidence_high=round(premium * 1.15, 2),
            factors={},
            model_version="v1.0.0-onnx",
        )

    # ── โหมด 2: Heuristic (ใช้ก่อนมี model) ─────────────
    def _predict_heuristic(self, req: PricingRequest) -> PricingResponse:
        base = BASELINE_PREMIUMS.get(req.coverage_type, 10000.0)
        factors: dict[str, float] = {}

        # Factor 1: อายุรถ (รถเก่า → เบี้ยถูกลง, ลดปีละ 3%)
        vehicle_age = 2026 - req.vehicle_year
        age_factor = 1.0 - (vehicle_age * 0.03)
        age_factor = max(0.5, min(1.2, age_factor))     # clamp 0.5 - 1.2
        factors["vehicle_age"] = round(age_factor, 3)

        # Factor 2: ขนาดเครื่องยนต์ (cc สูง → แรง → เสี่ยงกว่า)
        cc_factor = 1.0
        if req.vehicle_cc > 2500:
            cc_factor = 1.3     # เครื่องใหญ่
        elif req.vehicle_cc > 1800:
            cc_factor = 1.15    # เครื่องกลาง-ใหญ่
        elif req.vehicle_cc < 1000:
            cc_factor = 0.85    # เครื่องเล็ก (eco car)
        factors["engine_cc"] = cc_factor

        # Factor 3: อายุคนขับ (อายุน้อย = ขับเร็ว → เสี่ยงกว่า)
        driver_factor = 1.0
        if req.customer_age < 25:
            driver_factor = 1.4     # คนขับอายุน้อย +40%
        elif req.customer_age > 60:
            driver_factor = 1.15    # สูงอายุ +15%
        factors["driver_age"] = driver_factor

        # Factor 4: ประสบการณ์ขับ (ขับนาน → ชำนาญ → เบี้ยลด)
        exp_factor = max(0.8, 1.0 - (req.driving_years * 0.02))
        factors["driving_experience"] = round(exp_factor, 3)

        # Factor 5: ประวัติเคลม (เคลมบ่อย → เสี่ยงสูง → เบี้ยเพิ่ม)
        claim_factor = 1.0 + (req.claims_history * 0.15)
        factors["claims_history"] = round(claim_factor, 3)

        # ── คำนวณเบี้ยสุดท้าย ────────────────────────────
        premium = base * age_factor * cc_factor * driver_factor * exp_factor * claim_factor
        premium = round(max(premium, 500.0), 2)     # ขั้นต่ำ 500 บาท

        return PricingResponse(
            predicted_premium=premium,
            confidence_low=round(premium * 0.80, 2),     # ± 20% confidence
            confidence_high=round(premium * 1.20, 2),
            factors=factors,
            model_version="v0.1.0-heuristic",
        )

    def health(self) -> dict:
        model = registry.get(MODEL_NAME)
        return {
            "engine": self.name,
            "status": "ok",
            "mode": "onnx" if model else "heuristic",
        }
