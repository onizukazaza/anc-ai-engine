# =============================================================================
# fraud/schema.py — Fraud Detection Schema (สัญญา request/response)
# =============================================================================
#
# Go API ส่ง JSON ตาม FraudRequest → Python คืน FraudResponse
# Pydantic validate ทุก field อัตโนมัติ (ผิด type = 422 error)
#
# ตัวอย่างค่าที่น่าสงสัย:
#   days_since_policy_start: 3  → ซื้อแล้วเคลมเร็วมาก
#   claim_hour: 2               → เคลมตี 2
#   claim_amount: 85,000        → vs benchmark 15,000 (5.6x!)
# =============================================================================

from pydantic import BaseModel, Field


# ── Request: ข้อมูลที่ Go API ส่งมา ─────────────────────
class FraudRequest(BaseModel):
    """ข้อมูล claim สำหรับวิเคราะห์ fraud."""

    # 1. ข้อมูล claim
    claim_id: str = Field(description="รหัส claim")
    policy_id: str = Field(description="รหัสกรมธรรม์")

    # 2. เวลา (temporal)
    days_since_policy_start: int = Field(ge=0, description="จำนวนวันหลังซื้อกรมธรรม์")
    claim_hour: int = Field(ge=0, le=23, description="ชั่วโมงที่เคลม (0-23)")
    claims_last_6_months: int = Field(ge=0, description="จำนวนเคลมใน 6 เดือนล่าสุด")

    # 3. เงิน (financial)
    claim_amount: float = Field(gt=0, description="จำนวนเงินที่เคลม (บาท)")
    estimated_repair_cost: float = Field(gt=0, description="ค่าซ่อมมาตรฐาน benchmark (บาท)")

    # 4. รถ (vehicle)
    vehicle_age_years: int = Field(ge=0, description="อายุรถ (ปี)")
    vehicle_brand: str = Field(description="ยี่ห้อรถ")

    # 5. สถานที่ (location)
    province: str = Field(description="จังหวัดที่เกิดเหตุ")
    same_location_claims: int = Field(ge=0, default=0, description="จำนวนเคลมในจุดเดียวกัน")

    model_config = {"json_schema_extra": {"examples": [
        {
            "claim_id": "CLM-2026-001",
            "policy_id": "POL-2026-001",
            "days_since_policy_start": 5,
            "claim_hour": 3,
            "claims_last_6_months": 2,
            "claim_amount": 85000.0,
            "estimated_repair_cost": 15000.0,
            "vehicle_age_years": 12,
            "vehicle_brand": "Toyota",
            "province": "กรุงเทพมหานคร",
            "same_location_claims": 3,
        }
    ]}}


# ── Response: ผลวิเคราะห์ที่ส่งกลับ ─────────────────────
class FraudResponse(BaseModel):
    """ผลคะแนน fraud scoring."""

    claim_id: str                                                                 # รหัส claim เดิม
    score: float = Field(ge=0, le=100, description="คะแนนความเสี่ยง (0=ปกติ, 100=ทุจริต)")
    risk_level: str = Field(description="ระดับ: low | medium | high")
    flags: list[str] = Field(default_factory=list, description="สัญญาณที่ตรวจพบ")  # เช่น ["late_night_claim"]
    model_version: str = Field(description="เวอร์ชัน model ที่ใช้ทำนาย")
