# =============================================================================
# pricing/schema.py — Pricing Prediction Schema (สัญญา request/response)
# =============================================================================
#
# Go API ส่ง JSON ตาม PricingRequest → Python คืน PricingResponse
# fields เรียงตามหมวด: รถ → ลูกค้า → ประเภทประกัน
# =============================================================================

from pydantic import BaseModel, Field


# ── Request: ข้อมูลที่ Go API ส่งมา ─────────────────────
class PricingRequest(BaseModel):
    """ข้อมูลรถ + ลูกค้า สำหรับทำนายเบี้ย."""

    # 1. ข้อมูลรถ
    vehicle_brand: str = Field(description="ยี่ห้อรถ เช่น Toyota")
    vehicle_model: str = Field(description="รุ่นรถ เช่น Yaris")
    vehicle_year: int = Field(ge=1990, description="ปีผลิต")
    vehicle_cc: int = Field(gt=0, description="ขนาดเครื่องยนต์ (cc)")
    vehicle_usage: str = Field(description="personal | commercial")

    # 2. ข้อมูลลูกค้า
    customer_age: int = Field(ge=18, le=100, description="อายุลูกค้า")
    customer_gender: str = Field(description="male | female")
    province: str = Field(description="จังหวัด")
    driving_years: int = Field(ge=0, description="ประสบการณ์ขับรถ (ปี)")
    claims_history: int = Field(ge=0, default=0, description="จำนวนเคลมย้อนหลัง")

    # 3. ประเภทประกัน
    coverage_type: str = Field(description="type1 | type2 | type2plus | type3 | type3plus | cmi")

    model_config = {"json_schema_extra": {"examples": [
        {
            "vehicle_brand": "Toyota",
            "vehicle_model": "Yaris",
            "vehicle_year": 2023,
            "vehicle_cc": 1200,
            "vehicle_usage": "personal",
            "customer_age": 35,
            "customer_gender": "male",
            "province": "กรุงเทพมหานคร",
            "driving_years": 10,
            "claims_history": 0,
            "coverage_type": "type1",
        }
    ]}}


# ── Response: ผลทำนายที่ส่งกลับ ──────────────────────────
class PricingResponse(BaseModel):
    """ผลทำนายเบี้ยประกัน."""

    predicted_premium: float = Field(gt=0, description="เบี้ยประกันที่ทำนาย (บาท/ปี)")
    confidence_low: float = Field(description="ขอบล่าง (บาท)")
    confidence_high: float = Field(description="ขอบบน (บาท)")
    factors: dict[str, float] = Field(
        default_factory=dict,
        description="ปัจจัยที่มีผล เช่น {vehicle_age: 0.91, driver_age: 1.4}",
    )
    model_version: str = Field(description="เวอร์ชัน model ที่ใช้ทำนาย")
