# =============================================================================
# ocr/preprocessor.py — แปลง base64 image → PIL Image / numpy array
# =============================================================================
#
# PaddleOCR รับ input เป็น numpy array (image)
# class นี้ทำหน้าที่:
#   1. decode base64 → bytes
#   2. bytes → PIL Image
#   3. PIL Image → numpy array (RGB)
# =============================================================================

import base64
import io

import numpy as np
from PIL import Image

from core.base import ABCPreprocessor


class OCRPreprocessor(ABCPreprocessor):
    """แปลง base64 image → numpy array สำหรับ PaddleOCR."""

    def transform(self, image_base64: str) -> np.ndarray:
        # Step 1: decode base64 → bytes
        image_bytes = base64.b64decode(image_base64)

        # Step 2: bytes → PIL Image (RGB)
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        # Step 3: PIL Image → numpy array
        return np.array(image)
