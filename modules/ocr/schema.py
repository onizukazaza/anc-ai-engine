# =============================================================================
# ocr/schema.py — OCR Schema (สัญญา request/response)
# =============================================================================
#
# รับรูปภาพเอกสาร → คืนข้อความที่อ่านได้ + ตำแหน่งที่พบ
#
# รองรับเอกสาร:
#   - บัตรประชาชน (id_card)
#   - ใบขับขี่ (driving_license)
#   - ทะเบียนรถ (vehicle_registration)
#   - เอกสารทั่วไป (general)
# =============================================================================

from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────
class OCRRequest(BaseModel):
    """ข้อมูลรูปภาพสำหรับทำ OCR."""

    image_base64: str = Field(description="รูปภาพเข้ารหัส base64 (PNG, JPG)")
    document_type: str = Field(
        default="general",
        description="ประเภทเอกสาร: id_card | driving_license | vehicle_registration | general",
    )
    language: str = Field(default="th", description="ภาษาหลัก: th | en")


# ── ข้อมูลข้อความ 1 ชิ้นที่พบ ────────────────────────────
class TextRegion(BaseModel):
    """ข้อความ 1 ชิ้นที่ OCR อ่านได้ + ตำแหน่ง + ความมั่นใจ."""

    text: str = Field(description="ข้อความที่อ่านได้")
    confidence: float = Field(ge=0, le=1, description="ความมั่นใจ (0-1)")
    bbox: list[list[float]] = Field(description="พิกัด bounding box [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]")


# ── Response ─────────────────────────────────────────────
class OCRResponse(BaseModel):
    """ผลลัพธ์ OCR ทั้งหมด."""

    document_type: str = Field(description="ประเภทเอกสาร")
    full_text: str = Field(description="ข้อความทั้งหมดรวมกัน")
    regions: list[TextRegion] = Field(default_factory=list, description="ข้อความแต่ละชิ้นที่พบ")
    extracted_fields: dict[str, str] = Field(
        default_factory=dict,
        description="ข้อมูลที่ดึงได้ตามประเภทเอกสาร เช่น {name: '...', id_number: '...'}",
    )
    model_version: str = Field(description="เวอร์ชัน model ที่ใช้")
