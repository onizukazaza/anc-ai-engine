# =============================================================================
# ocr/engine.py — OCR Engine (PaddleOCR)
# =============================================================================
#
# อ่านข้อความจากรูปภาพเอกสาร
#
# มี 2 โหมด:
#   1. PaddleOCR  → ถ้า paddleocr ติดตั้งแล้ว (แม่นยำ, รองรับ Thai/English)
#   2. Stub       → ถ้ายังไม่ได้ติดตั้ง (คืน placeholder สำหรับ dev/test)
#
# Flow:
#   OCRRequest → decode base64 → PaddleOCR → OCRResponse
# =============================================================================

from __future__ import annotations

from typing import Any

import structlog

from core.base import ABCEngine
from modules.ocr.preprocessor import OCRPreprocessor
from modules.ocr.schema import OCRRequest, OCRResponse, TextRegion

logger = structlog.get_logger()

# ── Lazy import PaddleOCR (optional dependency) ──────────
_paddle_ocr_instance = None


def _get_paddle_ocr():  # type: ignore[no-untyped-def]
    """โหลด PaddleOCR แบบ lazy — ครั้งแรกที่เรียกเท่านั้น."""
    global _paddle_ocr_instance
    if _paddle_ocr_instance is not None:
        return _paddle_ocr_instance
    try:
        from paddleocr import PaddleOCR

        _paddle_ocr_instance = PaddleOCR(use_angle_cls=True, lang="th", show_log=False)
        logger.info("paddleocr_loaded")
        return _paddle_ocr_instance
    except ImportError:
        logger.warning("paddleocr_not_installed", hint="pip install 'anc-ai-engine[ocr]'")
        return None


class OCREngine(ABCEngine):

    def __init__(self) -> None:
        self._preprocessor = OCRPreprocessor()

    @property
    def name(self) -> str:
        return "ocr"

    # ── จุดเข้าหลัก ──────────────────────────────────────
    def predict(self, req: OCRRequest) -> OCRResponse:
        """อ่านข้อความจากรูปภาพ — เลือก PaddleOCR หรือ stub อัตโนมัติ."""
        ocr = _get_paddle_ocr()
        if ocr is not None:
            return self._predict_paddle(ocr, req)
        return self._predict_stub(req)

    # ── โหมด 1: PaddleOCR ────────────────────────────────
    def _predict_paddle(self, ocr: Any, req: OCRRequest) -> OCRResponse:
        # Step 1: แปลง base64 → numpy array
        image_array = self._preprocessor.transform(req.image_base64)

        # Step 2: รัน PaddleOCR
        results = ocr.ocr(image_array, cls=True)

        # Step 3: แปลงผลลัพธ์
        regions: list[TextRegion] = []
        texts: list[str] = []

        if results and results[0]:
            for line in results[0]:
                bbox = line[0]              # [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
                text = line[1][0]           # ข้อความ
                confidence = line[1][1]     # ความมั่นใจ

                regions.append(TextRegion(
                    text=text,
                    confidence=round(float(confidence), 4),
                    bbox=bbox,
                ))
                texts.append(text)

        full_text = "\n".join(texts)

        # Step 4: ดึง fields ตามประเภทเอกสาร
        extracted = _extract_fields(req.document_type, full_text, regions)

        return OCRResponse(
            document_type=req.document_type,
            full_text=full_text,
            regions=regions,
            extracted_fields=extracted,
            model_version="paddleocr-v2",
        )

    # ── โหมด 2: Stub (ใช้ตอน dev/test ยังไม่ติดตั้ง paddle) ──
    def _predict_stub(self, req: OCRRequest) -> OCRResponse:
        logger.warning("ocr_stub_mode", hint="install paddleocr for real OCR")
        return OCRResponse(
            document_type=req.document_type,
            full_text="[stub] PaddleOCR not installed",
            regions=[],
            extracted_fields={},
            model_version="v0.1.0-stub",
        )

    def health(self) -> dict:
        ocr = _get_paddle_ocr()
        return {
            "engine": self.name,
            "status": "ok" if ocr else "degraded",
            "mode": "paddleocr" if ocr else "stub",
        }


# ── Field Extraction ─────────────────────────────────────

def _extract_fields(
    doc_type: str,
    full_text: str,
    regions: list[TextRegion],
) -> dict[str, str]:
    """ดึงข้อมูลเฉพาะตามประเภทเอกสาร (rule-based, ปรับปรุงได้ทีหลัง)."""
    if doc_type == "id_card":
        return _extract_id_card(full_text)
    if doc_type == "driving_license":
        return _extract_driving_license(full_text)
    if doc_type == "vehicle_registration":
        return _extract_vehicle_registration(full_text)
    return {}


def _extract_id_card(text: str) -> dict[str, str]:
    """ดึงข้อมูลจากบัตรประชาชน (rule-based placeholder)."""
    import re

    fields: dict[str, str] = {}
    # หาเลขบัตร 13 หลัก
    id_match = re.search(r"\d[\s-]?\d{4}[\s-]?\d{5}[\s-]?\d{2}[\s-]?\d", text)
    if id_match:
        fields["id_number"] = re.sub(r"[\s-]", "", id_match.group())
    return fields


def _extract_driving_license(text: str) -> dict[str, str]:
    """ดึงข้อมูลจากใบขับขี่ (rule-based placeholder)."""
    return {}


def _extract_vehicle_registration(text: str) -> dict[str, str]:
    """ดึงข้อมูลจากทะเบียนรถ (rule-based placeholder)."""
    return {}
