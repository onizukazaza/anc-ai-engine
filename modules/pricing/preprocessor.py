# =============================================================================
# pricing/preprocessor.py — แปลง PricingRequest → numpy array
# =============================================================================
#
# ONNX model รับ input เป็น numpy array เท่านั้น
# class นี้ทำหน้าที่แปลง request → ตัวเลข 9 ช่อง (features)
#
# Features (ลำดับต้องตรงกับตอน train):
#   [0] vehicle_brand     — ยี่ห้อรถ (encoded เป็นตัวเลข)
#   [1] vehicle_age       — อายุรถ (ปี)
#   [2] vehicle_cc        — ขนาดเครื่องยนต์
#   [3] vehicle_usage     — ใช้ส่วนตัว/พาณิชย์
#   [4] customer_age      — อายุผู้เอาประกัน
#   [5] customer_gender   — เพศ
#   [6] driving_years     — ประสบการณ์ขับ (ปี)
#   [7] claims_history    — ประวัติเคลม (ครั้ง)
#   [8] coverage_type     — ประเภทความคุ้มครอง
# =============================================================================

import numpy as np

from core.base import ABCPreprocessor
from modules.pricing.schema import PricingRequest

# ── Encoding Maps ────────────────────────────────────────
# แปลงข้อความ → ตัวเลข (ต้องตรงกับ training pipeline เป๊ะ)

BRAND_ENCODING: dict[str, int] = {
    "Toyota": 0, "Honda": 1, "Isuzu": 2, "Mitsubishi": 3,
    "Nissan": 4, "Mazda": 5, "Ford": 6, "Suzuki": 7,
    "MG": 8, "BMW": 9, "Mercedes-Benz": 10, "Other": 99,
}

COVERAGE_ENCODING: dict[str, int] = {
    "type1": 0, "type2plus": 1, "type2": 2,
    "type3plus": 3, "type3": 4, "cmi": 5,
}

USAGE_ENCODING: dict[str, int] = {"personal": 0, "commercial": 1}
GENDER_ENCODING: dict[str, int] = {"male": 0, "female": 1}


class PricingPreprocessor(ABCPreprocessor):
    """แปลง PricingRequest เป็น feature array สำหรับ ONNX model."""

    def transform(self, req: PricingRequest) -> np.ndarray:
        # สร้าง feature array — ลำดับต้องตรงกับ training pipeline
        features = [
            float(BRAND_ENCODING.get(req.vehicle_brand, 99)),   # [0] ยี่ห้อ
            float(2026 - req.vehicle_year),                      # [1] อายุรถ
            float(req.vehicle_cc),                               # [2] เครื่องยนต์
            float(USAGE_ENCODING.get(req.vehicle_usage, 0)),     # [3] การใช้งาน
            float(req.customer_age),                             # [4] อายุคนขับ
            float(GENDER_ENCODING.get(req.customer_gender, 0)),  # [5] เพศ
            float(req.driving_years),                            # [6] ปีที่ขับ
            float(req.claims_history),                           # [7] ประวัติเคลม
            float(COVERAGE_ENCODING.get(req.coverage_type, 0)),  # [8] ความคุ้มครอง
        ]

        return np.array([features], dtype=np.float32)  # shape: (1, 9)
