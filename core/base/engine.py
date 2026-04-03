# =============================================================================
# engine.py — Abstract Base Engine (สัญญาที่ทุก AI module ต้องทำตาม)
# =============================================================================
#
# ทุก module (fraud, pricing, ocr, ...) ต้อง implement class นี้
# เพื่อให้ main.py สามารถ auto-discover และจัดการ lifecycle ได้
#
# Contract:
#   name        → ชื่อ module (ใช้ทำ route prefix)
#   predict()   → จุดเข้าหลักสำหรับ inference
#   health()    → เช็คว่า engine พร้อมทำงานไหม
# =============================================================================

from abc import ABC, abstractmethod
from typing import Any


class ABCEngine(ABC):
    """สัญญาที่ AI engine ทุกตัวต้องทำตาม."""

    @property
    @abstractmethod
    def name(self) -> str:
        """ชื่อ module — ใช้เป็น route prefix เช่น 'fraud', 'pricing', 'ocr'."""
        ...

    @abstractmethod
    def predict(self, request: Any) -> Any:
        """จุดเข้าหลัก — รับ request, คืน response."""
        ...

    def health(self) -> dict[str, Any]:
        """เช็คสถานะ engine (override ได้ถ้าต้องการ custom check)."""
        return {"engine": self.name, "status": "ok"}
