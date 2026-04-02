# ANC AI Engine

> AI/ML Service สำหรับ ANC Insurance Portal  
> ทำงานร่วมกับ [anc-portal-be-fake](../anc-portal-be-fake/) (Go API) ผ่าน HTTP

---

## Tech Stack (2026)

| Category | Technology | ทำไมถึงเลือก |
|----------|-----------|-------------|
| **Language** | Python 3.12 | Ecosystem ML ใหญ่สุด |
| **API Framework** | FastAPI | async, auto docs, Pydantic v2 |
| **Package Manager** | UV | เร็วกว่า pip 10-100x |
| **Data Processing** | Polars | เร็วกว่า Pandas 5-10x, memory efficient |
| **Classical ML** | scikit-learn, XGBoost, LightGBM | อุตสาหกรรมมาตรฐาน |
| **Model Serving** | ONNX Runtime | vendor-neutral, ใช้ได้ทั้ง Python/Go/C++ |
| **Experiment Tracking** | MLflow | track ทุก experiment, compare models |
| **Observability** | OpenTelemetry + structlog | เข้ากับ Go API stack เดียวกัน |
| **Linter** | Ruff | เร็วกว่า flake8+black+isort 100x |
| **Testing** | pytest | มาตรฐาน Python testing |
| **Container** | Docker (multi-stage, non-root) | เข้ากับ K8s deployment ที่มี |

---

## โครงสร้างโปรเจกต์

```
anc-ai-engine/
├── app/                        ← FastAPI application layer
│   ├── main.py                 ← App factory + lifespan
│   ├── config.py               ← Pydantic Settings (env-based)
│   └── routes/                 ← API endpoints
│       ├── health.py           ← /healthz, /ready
│       ├── fraud.py            ← POST /api/v1/fraud/score
│       └── pricing.py          ← POST /api/v1/pricing/predict
│
├── core/                       ← ML business logic
│   ├── model_registry.py       ← Load/manage ONNX models
│   ├── engines/                ← ML engines (predict logic)
│   │   ├── fraud_engine.py     ← Fraud detection (ONNX + rule fallback)
│   │   └── pricing_engine.py   ← Premium pricing (ONNX + heuristic fallback)
│   ├── preprocessors/          ← Feature engineering
│   │   ├── fraud_preprocessor.py
│   │   └── pricing_preprocessor.py
│   └── schemas/                ← Pydantic models (request/response)
│       ├── fraud.py
│       └── pricing.py
│
├── training/                   ← Model training scripts
│   ├── train_fraud.py          ← Train fraud model → ONNX
│   ├── train_pricing.py        ← Train pricing model → ONNX
│   └── notebooks/              ← Jupyter EDA notebooks
│
├── models/                     ← Trained model files (.onnx)
├── data/                       ← Training data (.csv, .parquet)
├── tests/                      ← Unit tests
│   ├── test_fraud_engine.py
│   └── test_pricing_engine.py
│
├── pyproject.toml              ← Dependencies (UV/pip compatible)
├── Dockerfile                  ← Multi-stage build
├── docker-compose.yaml         ← Local development
├── .env.example                ← Environment template
└── .gitignore
```

---

## Quick Start

### 1. Install (UV — แนะนำ)

```bash
# ติดตั้ง UV (ถ้ายังไม่มี)
curl -LsSf https://astral.sh/uv/install.sh | sh

# สร้าง venv + install dependencies
uv venv
uv pip install -e ".[dev]"
```

### 2. Run

```bash
# Copy .env
cp .env.example .env

# Start server
uvicorn app.main:create_app --factory --reload --port 8000

# หรือ Docker
docker compose up
```

### 3. Test

```bash
pytest -v
```

### 4. Try API

```bash
# Health check
curl http://localhost:8000/healthz

# Fraud scoring
curl -X POST http://localhost:8000/api/v1/fraud/score \
  -H "Content-Type: application/json" \
  -d '{
    "claim_id": "CLM-001",
    "policy_id": "POL-001",
    "days_since_policy_start": 5,
    "claim_hour": 3,
    "claims_last_6_months": 4,
    "claim_amount": 85000,
    "estimated_repair_cost": 15000,
    "vehicle_age_years": 12,
    "vehicle_brand": "Toyota",
    "province": "กรุงเทพมหานคร",
    "same_location_claims": 3
  }'

# Pricing prediction
curl -X POST http://localhost:8000/api/v1/pricing/predict \
  -H "Content-Type: application/json" \
  -d '{
    "vehicle_brand": "Toyota",
    "vehicle_model": "Yaris",
    "vehicle_year": 2023,
    "vehicle_cc": 1200,
    "vehicle_usage": "personal",
    "customer_age": 35,
    "customer_gender": "male",
    "province": "กรุงเทพมหานคร",
    "driving_years": 10,
    "claims_history": 0,
    "coverage_type": "type1"
  }'
```

---

## เชื่อมกับ Go API (anc-portal-be-fake)

### Architecture

```
┌─────────────────┐       HTTP/JSON       ┌─────────────────┐
│   Go API        │──────────────────────▶│  Python AI      │
│   (Fiber)       │◀──────────────────────│  (FastAPI)      │
│                 │                        │                 │
│  port 20000     │                        │  port 8000      │
│                 │                        │                 │
│  adapters/      │                        │  core/engines/  │
│   external/     │                        │   fraud_engine  │
│    ml_client.go │                        │   pricing_engine│
└─────────────────┘                        └─────────────────┘
```

### Go adapter ตัวอย่าง

```go
// internal/modules/cmi/adapters/external/ml_client.go
type MLClient struct {
    client *httpclient.Client
    url    string
}

func (c *MLClient) ScoreFraud(ctx context.Context, claim FraudInput) (FraudResult, error) {
    return httpclient.Post[FraudResult](ctx, c.client, c.url+"/api/v1/fraud/score", claim)
}
```

---

## ML Features

| Feature | Status | รายละเอียด |
|---------|--------|-----------|
| Fraud Detection | ✅ Rule-based ready | ONNX model เมื่อมี training data |
| Premium Pricing | ✅ Heuristic ready | ONNX model เมื่อมี training data |
| Document OCR | 📋 Planned | PaddleOCR (optional dependency) |
| Churn Prediction | 📋 Planned | Kafka async scoring |
| Recommendation | 📋 Planned | Smart quotation ranking |

### Fallback Strategy

ทุก engine มี **2 โหมด**:
1. **ONNX model** — ถ้ามี trained model ใน `models/`
2. **Rule-based fallback** — ถ้ายังไม่มี model (ใช้ได้เลยวันนี้)

```
model exists?
  ├─ YES → ONNX inference (fast, accurate)
  └─ NO  → Rule-based heuristic (works immediately)
```

---

## Training Pipeline

```bash
# 1. EDA ใน Jupyter
uv pip install -e ".[training]"
jupyter lab training/notebooks/

# 2. Train model
python -m training.train_fraud --data data/claims.csv --output models/fraud_v1.onnx
python -m training.train_pricing --data data/premiums.csv --output models/pricing_v1.onnx

# 3. Track experiments
mlflow ui  # → http://localhost:5000
```

---

## Deployment

### Docker (standalone)

```bash
docker build -t anc-ai-engine .
docker run -p 8000:8000 -v ./models:/app/models:ro anc-ai-engine
```

### ร่วมกับ Go API (docker-compose)

เพิ่มใน `anc-portal-be-fake/deployments/local/docker-compose.yaml`:

```yaml
ai-engine:
  build: { context: ../../anc-ai-engine }
  ports: ["8000:8000"]
  volumes: ["../../anc-ai-engine/models:/app/models:ro"]
```
