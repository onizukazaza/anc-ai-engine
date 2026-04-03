# =============================================================================
# config.py — ค่าตั้งต้นของแอป (อ่านจาก .env อัตโนมัติ)
# =============================================================================
#
# ลำดับการอ่าน:
#   1. ตัวแปร environment  (เช่น AI_PORT=9000)
#   2. ไฟล์ .env           (เช่น AI_PORT=8000)
#   3. ค่า default         (ที่กำหนดไว้ด้านล่าง)
#
# ทุกค่ามี prefix "AI_" → ตัวแปร AI_DEBUG=true จะ map เป็น debug=True
# =============================================================================

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """ค่าตั้งต้นทั้งหมด — แก้ผ่าน .env หรือ environment variables."""

    model_config = {"env_file": ".env", "env_prefix": "AI_"}

    # ── Step 1: ข้อมูลแอป ────────────────────────────────
    app_name: str = "anc-ai-engine"
    app_version: str = "0.1.0"
    debug: bool = False                     # True = เปิด /docs (Swagger)
    log_level: str = "INFO"                 # DEBUG | INFO | WARNING | ERROR

    # ── Step 2: Server ───────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1

    # ── Step 3: ML Models ────────────────────────────────
    model_dir: str = "models"               # โฟลเดอร์เก็บไฟล์ .onnx
    fraud_model: str = "fraud_v1.onnx"      # ชื่อไฟล์ fraud model
    pricing_model: str = "pricing_v1.onnx"  # ชื่อไฟล์ pricing model

    # ── Step 4: MLflow (ติดตาม experiment) ────────────────
    mlflow_tracking_uri: str = "sqlite:///mlflow.db"
    mlflow_experiment: str = "anc-ai"

    # ── Step 5: Observability (ปิดได้) ───────────────────
    otel_enabled: bool = False
    otel_exporter_url: str = "http://localhost:4317"
    otel_service_name: str = "anc-ai-engine"

    # ── Step 6: Security ─────────────────────────────────
    cors_origins: list[str] = ["http://localhost:20000"]  # Go API origin เท่านั้น


# สร้าง instance เดียว — import ได้ทุกที่
settings = Settings()
