# =============================================================================
# fraud/preprocessor.py — แปลง FraudRequest → numpy array
# =============================================================================
#
# ONNX model รับ input เป็น numpy array เท่านั้น
# class นี้ทำหน้าที่แปลง request → ตัวเลข 8 ช่อง (features)
#
# Features (ลำดับต้องตรงกับตอน train):
#   [0] days_since_policy_start  — วันนับจากซื้อกรมธรรม์
#   [1] claim_hour              — ชั่วโมงที่เคลม (0-23)
#   [2] claims_last_6_months    — จำนวนเคลมใน 6 เดือน
#   [3] claim_amount            — เงินเคลม (บาท)
#   [4] estimated_repair_cost   — ค่าซ่อมประเมิน (บาท)
#   [5] repair_ratio            — อัตราส่วน claim/repair
#   [6] vehicle_age_years       — อายุรถ (ปี)
#   [7] same_location_claims    — เคลมที่เดิมกี่ครั้ง
# =============================================================================

import numpy as np

from core.base import ABCPreprocessor
from modules.fraud.schema import FraudRequest


class FraudPreprocessor(ABCPreprocessor):
    """แปลง FraudRequest เป็น feature array สำหรับ ONNX model."""

    def transform(self, req: FraudRequest) -> np.ndarray:
        # คำนวณ repair ratio (ป้องกันหารศูนย์)
        repair_ratio = (
            req.claim_amount / req.estimated_repair_cost
            if req.estimated_repair_cost > 0
            else 0.0
        )

        # สร้าง feature array — ลำดับต้องตรงกับ training pipeline
        features = [
            float(req.days_since_policy_start),     # [0]
            float(req.claim_hour),                   # [1]
            float(req.claims_last_6_months),         # [2]
            float(req.claim_amount),                 # [3]
            float(req.estimated_repair_cost),        # [4]
            repair_ratio,                            # [5]
            float(req.vehicle_age_years),            # [6]
            float(req.same_location_claims),         # [7]
        ]

        return np.array([features], dtype=np.float32)  # shape: (1, 8)
