# >> Model Registry — loads and manages ML models in memory.
# Singleton pattern: models loaded once at startup, shared across requests.

from pathlib import Path

import structlog
import onnxruntime as ort

from app.config import settings

logger = structlog.get_logger()


class ModelRegistry:
    """Manages loaded ML models. Thread-safe for read after startup."""

    def __init__(self) -> None:
        self._models: dict[str, ort.InferenceSession] = {}

    def load_all(self) -> None:
        """Load all configured models from disk."""
        model_dir = Path(settings.model_dir)
        if not model_dir.exists():
            logger.warning("model_dir_not_found", path=str(model_dir))
            return

        for model_file in model_dir.glob("*.onnx"):
            self._load_one(model_file.stem, model_file)

    def _load_one(self, name: str, path: Path) -> None:
        try:
            session = ort.InferenceSession(
                str(path),
                providers=["CPUExecutionProvider"],
            )
            self._models[name] = session
            logger.info("model_loaded", name=name, path=str(path))
        except Exception:
            logger.exception("model_load_failed", name=name, path=str(path))

    def get(self, name: str) -> ort.InferenceSession | None:
        return self._models.get(name)

    def count(self) -> int:
        return len(self._models)

    def unload_all(self) -> None:
        self._models.clear()
        logger.info("all_models_unloaded")


# >> Singleton instance
registry = ModelRegistry()
