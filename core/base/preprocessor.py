# =============================================================================
# preprocessor.py — Abstract Base Preprocessor
# =============================================================================
#
# ทุก module ที่ต้องแปลงข้อมูลก่อนยิง model ต้อง implement class นี้
# เช่น: แปลง JSON → numpy array, แปลง image → tensor
# =============================================================================

from abc import ABC, abstractmethod
from typing import Any


class ABCPreprocessor(ABC):
    """สัญญาที่ preprocessor ทุกตัวต้องทำตาม."""

    @abstractmethod
    def transform(self, data: Any) -> Any:
        """แปลงข้อมูล input → format ที่ model ต้องการ."""
        ...
