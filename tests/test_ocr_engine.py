# =============================================================================
# test_ocr_engine.py — ทดสอบ OCR Engine (stub mode)
# =============================================================================
#
# ทดสอบโหมด stub (ไม่ต้องติดตั้ง PaddleOCR)
#
# สิ่งที่ทดสอบ:
#   1. stub mode คืน response ถูกต้อง
#   2. engine name = "ocr"
#   3. health check ทำงานได้
#   4. preprocessor แปลง base64 → numpy array
# =============================================================================

import base64
import io

import numpy as np
from PIL import Image

from modules.ocr.engine import OCREngine
from modules.ocr.preprocessor import OCRPreprocessor
from modules.ocr.schema import OCRRequest


def _make_test_image_base64() -> str:
    """สร้างรูป test ขนาด 100x50 เข้ารหัส base64."""
    img = Image.new("RGB", (100, 50), color=(255, 255, 255))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


engine = OCREngine()


# ── Test 1: Engine name ──────────────────────────────────
def test_engine_name() -> None:
    assert engine.name == "ocr"


# ── Test 2: Stub mode returns valid response ─────────────
def test_stub_mode_returns_response() -> None:
    """เมื่อไม่ได้ติดตั้ง PaddleOCR → stub mode → คืน response ว่าง."""
    req = OCRRequest(
        image_base64=_make_test_image_base64(),
        document_type="general",
    )
    resp = engine.predict(req)
    assert resp.document_type == "general"
    assert isinstance(resp.full_text, str)
    assert isinstance(resp.regions, list)
    assert isinstance(resp.extracted_fields, dict)
    assert resp.model_version is not None


# ── Test 3: Health check ─────────────────────────────────
def test_health_check() -> None:
    health = engine.health()
    assert health["engine"] == "ocr"
    assert health["status"] in ("ok", "degraded")


# ── Test 4: Preprocessor แปลง base64 → numpy ─────────────
def test_preprocessor_transform() -> None:
    """base64 PNG → numpy array shape (50, 100, 3)."""
    preprocessor = OCRPreprocessor()
    b64 = _make_test_image_base64()
    result = preprocessor.transform(b64)
    assert isinstance(result, np.ndarray)
    assert result.shape == (50, 100, 3)     # H, W, C
    assert result.dtype == np.uint8


# ── Test 5: ABCEngine compliance ─────────────────────────
def test_is_abc_engine() -> None:
    """OCREngine ต้อง implement ABCEngine."""
    from core.base import ABCEngine
    assert isinstance(engine, ABCEngine)
