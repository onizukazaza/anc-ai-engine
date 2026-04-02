# >> Settings — loaded from environment variables / .env file.
# Pydantic Settings v2 pattern: type-safe, validated, auto-loaded.

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings — override via environment variables or .env file."""

    model_config = {"env_file": ".env", "env_prefix": "AI_"}

    # >> App
    app_name: str = "anc-ai-engine"
    app_version: str = "0.1.0"
    debug: bool = False
    log_level: str = "INFO"

    # >> Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1

    # >> Model paths
    model_dir: str = "models"
    fraud_model: str = "fraud_v1.onnx"
    pricing_model: str = "pricing_v1.onnx"

    # >> MLflow (experiment tracking)
    mlflow_tracking_uri: str = "sqlite:///mlflow.db"
    mlflow_experiment: str = "anc-ai"

    # >> OpenTelemetry
    otel_enabled: bool = False
    otel_exporter_url: str = "http://localhost:4317"
    otel_service_name: str = "anc-ai-engine"

    # >> CORS (Go API origin)
    cors_origins: list[str] = ["http://localhost:20000"]


settings = Settings()
