# =============================================================================
# model_registry.py — ตัวจัดการ ML Models
# =============================================================================
#
# หน้าที่:
#   1. โหลดไฟล์ .onnx ทั้งหมดจาก models/ ตอน startup
#   2. เก็บ model ไว้ใน memory (dict)
#   3. ให้ engine เรียก .get(name) เพื่อหยิบ model มาใช้
#
# Lifecycle:
#   app startup → registry.load_all()
#                 ↓
#   engine      → registry.get("fraud_v1")  → InferenceSession | None
#                 ↓
#   app shutdown → registry.unload_all()
#
# ถ้ายังไม่มีไฟล์ .onnx → get() return None → engine ใช้ fallback แทน
# =============================================================================

from pathlib import Path

import onnxruntime as ort
import structlog

from app.config import settings

logger = structlog.get_logger()


class ModelRegistry:
    """จัดการ ONNX models — โหลดครั้งเดียว, ใช้ได้ทุก request."""

    def __init__(self) -> None:
        self._models: dict[str, ort.InferenceSession] = {}

    # ── โหลด model ทั้งหมดจาก disk ─────────────────────
    def load_all(self) -> None:
        """สแกน models/ แล้วโหลดทุกไฟล์ .onnx."""
        model_dir = Path(settings.model_dir)

        if not model_dir.exists():
            logger.warning("model_dir_not_found", path=str(model_dir))
            return

        for model_file in model_dir.glob("*.onnx"):
            self._load_one(model_file.stem, model_file)

    def _load_one(self, name: str, path: Path) -> None:
        """โหลด 1 ไฟล์ .onnx เข้า memory."""
        try:
            session = ort.InferenceSession(
                str(path),
                providers=["CPUExecutionProvider"],  # ใช้ CPU (ไม่ต้อง GPU)
            )
            self._models[name] = session
            logger.info("model_loaded", name=name, path=str(path))
        except Exception:
            logger.exception("model_load_failed", name=name, path=str(path))

    # ── หยิบ model มาใช้ ───────────────────────────────
    def get(self, name: str) -> ort.InferenceSession | None:
        """หยิบ model ตามชื่อ — None ถ้ายังไม่มี."""
        return self._models.get(name)

    def count(self) -> int:
        return len(self._models)

    # ── ล้าง model ทั้งหมด ─────────────────────────────
    def unload_all(self) -> None:
        """ล้าง model ทั้งหมดออกจาก memory (ใช้ตอน shutdown)."""
        self._models.clear()
        logger.info("all_models_unloaded")


# ── Singleton ────────────────────────────────────────────
# สร้าง instance เดียว — ทุก engine ใช้ตัวเดียวกัน
registry = ModelRegistry()
