# =============================================================================
# ocr/routes.py — Document OCR API
# =============================================================================
#
# POST /api/v1/ocr/read
#   รับรูปภาพเอกสาร → คืนข้อความที่อ่านได้
#
# Flow:
#   request JSON (base64 image) → OCREngine → OCRResponse
# =============================================================================

from fastapi import APIRouter

from modules.ocr.engine import OCREngine
from modules.ocr.schema import OCRRequest, OCRResponse

router = APIRouter(prefix="/ocr", tags=["ocr"])
engine = OCREngine()


@router.post("/read", response_model=OCRResponse)
async def read_document(req: OCRRequest) -> OCRResponse:
    """รับรูปภาพเอกสาร → อ่านข้อความด้วย OCR."""
    return engine.predict(req)
