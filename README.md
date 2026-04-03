<div align="center">

# 🧠 ANC AI Engine

**AI/ML Service สำหรับ ANC Insurance Portal**

ทำงานร่วมกับ [anc-portal-be-fake](../anc-portal-be-fake/) (Go API) ผ่าน HTTP

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-005CED?logo=onnx&logoColor=white)](https://onnxruntime.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 📑 สารบัญ

| # | หัวข้อ | คำอธิบาย |
|:-:|--------|---------|
| 1 | [ภาพรวม](#1--ภาพรวม) | สถาปัตยกรรมระดับสูง + โหมดทำนาย |
| 2 | [Architecture](#2--architecture--modular-monolith) | Modular Monolith — ก่อน vs หลัง |
| 3 | [โครงสร้างโปรเจกต์](#3--โครงสร้างโปรเจกต์) | แผนผัง directory |
| 4 | [แนวคิดหลัก](#4--แนวคิดหลัก) | ABCEngine, Auto-Discovery, Dual-Mode |
| 5 | [AI Modules](#5--ai-modules) | Fraud · Pricing · OCR |
| 6 | [Tech Stack](#6--tech-stack) | เทคโนโลยีที่ใช้ |
| 7 | [Quick Start](#7--quick-start) | ติดตั้ง + รัน + ทดสอบ |
| 8 | [API Reference](#8--api-reference) | Health · Fraud · Pricing · OCR |
| 9 | [เพิ่ม Module ใหม่](#9--เพิ่ม-module-ใหม่) | 3 ขั้นตอน — ไม่ต้องแก้ main.py |
| 10 | [Training Pipeline](#10--training-pipeline) | EDA → Train → Export .onnx |
| 11 | [เชื่อมกับ Go API](#11--เชื่อมกับ-go-api) | HTTP adapter pattern |
| 12 | [Deployment](#12--deployment) | Docker · Compose · ENV |

---

## 1. 🔭 ภาพรวม

ANC AI Engine คือบริการ AI/ML สำหรับ **ANC Insurance Portal**  
ออกแบบเป็น **Modular Monolith** — ทุก AI module อยู่ใน 1 service แต่แยก boundary ชัดเจน พร้อมแตกเป็น microservice ได้ในอนาคต

```
Go API (Fiber)                       Python AI (FastAPI)
port 20000                           port 8000
┌──────────────────┐   HTTP/JSON    ┌──────────────────────────────┐
│                  │───────────────▶│  modules/                     │
│  ml_client.go    │                │    fraud/    → ตรวจจับฉ้อฉล    │
│                  │◀───────────────│    pricing/  → คำนวณเบี้ย      │
│                  │                │    ocr/      → อ่านเอกสาร      │
└──────────────────┘                └──────────────────────────────┘
```

### 🎯 2 โหมดทำนาย (ทุก module)

| โหมด | เมื่อไหร่ | ความแม่นยำ |
|:-----|:----------|:----------|
| **ONNX Model** | มีไฟล์ `.onnx` ใน `models/` | ✅ สูง — train จากข้อมูลจริง |
| **Rule / Heuristic** | ยังไม่มี model | ⚡ ใช้งานได้ทันที (fallback) |

---

## 2. 🏗 Architecture — Modular Monolith

### ก่อน vs หลัง

```
Before (Layered)                     After (Modular Monolith)
─────────────────                    ──────────────────────────

app/routes/fraud.py ─┐               modules/
app/routes/pricing.py│               ├── fraud/          ← แยกเป็น 1 module
                     │               │   ├── engine.py
core/engines/        │               │   ├── preprocessor.py
  fraud_engine.py    │ → กระจาย      │   ├── schema.py
  pricing_engine.py  │   หลาย layer  │   └── routes.py
                     │               │
core/schemas/        │               ├── pricing/        ← แยกเป็น 1 module
  fraud.py           │               │   ├── engine.py
  pricing.py        ─┘               │   ├── ...
                                     │
                                     └── ocr/            ← เพิ่มได้ง่าย
                                         ├── engine.py
                                         ├── ...
```

### Request Flow

```
POST /api/v1/fraud/score
         │
         ▼
┌─ app/main.py ────────────────────────────────────────────────┐
│  Auto-Discovery: สแกน modules/ → ลงทะเบียน routes อัตโนมัติ   │
└──────────┬───────────────────────────────────────────────────┘
           │
           ▼
┌─ modules/fraud/ ─────────────────────────────────────────────┐
│                                                               │
│  routes.py          รับ request, validate ด้วย Pydantic       │
│       │                                                       │
│       ▼                                                       │
│  engine.py          FraudEngine(ABCEngine)                    │
│       │             มี model? → ONNX : Rules                  │
│       │                                                       │
│       ├──▶ preprocessor.py   แปลง request → numpy array       │
│       │                                                       │
│       ▼                                                       │
│  schema.py          FraudResponse (score, risk_level, flags)  │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

### ทำไมถึงเลือก Modular Monolith

| เกณฑ์ | Layered (เดิม) | Modular Monolith (ใหม่) | Microservices |
|:------|:--------------|:-----------------------|:-------------|
| เพิ่ม module ใหม่ | แก้ 4+ files | ✅ สร้าง 1 folder | สร้าง 1 service |
| Deploy | 1 container | ✅ 1 container | N containers |
| ความซับซ้อน | ต่ำ | ✅ ต่ำ-กลาง | สูง |
| Scale แยก module | ไม่ได้ | แยกทีหลังง่าย | ได้ |
| Ops cost | ต่ำ | ✅ ต่ำ | สูง |

> **Phase 1 (ตอนนี้):** Modular Monolith — ทุก module อยู่ใน 1 service  
> **Phase 2 (อนาคต):** แยก module ที่หนัก (OCR, vision) ออกเป็น microservice ได้ง่าย เพราะ boundary ชัดอยู่แล้ว

---

## 3. 📁 โครงสร้างโปรเจกต์

<details>
<summary><strong>📂 กดเพื่อดูแผนผัง directory เต็ม</strong></summary>

```
anc-ai-engine/
│
│── app/                           ← API Layer (เปลือกนอก)
│   ├── main.py                    สร้าง FastAPI + auto-discover modules
│   ├── config.py                  อ่านค่าจาก .env (prefix AI_)
│   └── routes/
│       └── health.py              GET /healthz, /ready
│
│── core/                          ← Shared Infrastructure
│   ├── base/                      ★ Abstract contracts
│   │   ├── engine.py              ABCEngine (name, predict, health)
│   │   └── preprocessor.py        ABCPreprocessor (transform)
│   └── model_registry.py          โหลด/จัดการ .onnx models (singleton)
│
│── modules/                       ★ AI Modules (หัวใจหลัก)
│   ├── fraud/                     ตรวจจับการฉ้อฉล
│   │   ├── engine.py              FraudEngine → ONNX / rule-based
│   │   ├── preprocessor.py        request → 8-dim numpy array
│   │   ├── schema.py              FraudRequest / FraudResponse
│   │   └── routes.py              POST /api/v1/fraud/score
│   │
│   ├── pricing/                   คำนวณเบี้ยประกัน
│   │   ├── engine.py              PricingEngine → ONNX / heuristic
│   │   ├── preprocessor.py        request → 9-dim numpy array
│   │   ├── schema.py              PricingRequest / PricingResponse
│   │   └── routes.py              POST /api/v1/pricing/predict
│   │
│   └── ocr/                       อ่านเอกสาร (PaddleOCR)
│       ├── engine.py              OCREngine → PaddleOCR / stub
│       ├── preprocessor.py        base64 → numpy array (RGB)
│       ├── schema.py              OCRRequest / OCRResponse
│       └── routes.py              POST /api/v1/ocr/read
│
│── training/                      ← Training Pipeline
│   ├── train_fraud.py             เทรน fraud → export .onnx
│   ├── train_pricing.py           เทรน pricing → export .onnx
│   └── notebooks/                 Jupyter EDA
│
│── models/                        ← ไฟล์ .onnx ที่ train แล้ว
│── data/                          ← ข้อมูลสำหรับ train
│── tests/                         ← Unit tests (19 tests)
│
│── pyproject.toml                 Dependencies + tools config
│── Dockerfile                     Multi-stage build (non-root)
│── docker-compose.yaml            Local development
└── README.md
```

</details>

---

## 4. 💡 แนวคิดหลัก

### 4.1 ABCEngine — Contract ที่ทุก Module ต้องทำตาม

```python
# core/base/engine.py
class ABCEngine(ABC):
    @property
    def name(self) -> str: ...        # ชื่อ module เช่น "fraud"
    def predict(self, request) -> Any: ...  # จุดเข้าหลัก
    def health(self) -> dict: ...     # ตรวจสอบพร้อมทำงานไหม
```

ทุก engine ต้อง implement 3 อย่างนี้ → ทำให้ app/main.py สามารถ
auto-discover และจัดการทุก module ด้วยวิธีเดียวกัน

### 4.2 Auto-Discovery — ลงทะเบียน Module อัตโนมัติ

```python
# app/main.py (ย่อ)
for module_info in pkgutil.iter_modules(modules.__path__):
    routes_mod = importlib.import_module(f"modules.{module_info.name}.routes")
    app.include_router(routes_mod.router, prefix="/api/v1")
```

เพิ่ม module ใหม่ → สร้าง folder ใน `modules/` → **ไม่ต้องแก้ main.py เลย**

### 4.3 Dual-Mode Prediction — ONNX + Fallback

```
engine.predict(request)
    │
    ├── model_registry.get("fraud_v1") → มี .onnx?
    │       │
    │   YES ▼                    NO ▼
    │   preprocessor.transform()  rule-based / heuristic
    │   onnx_session.run()        คำนวณจากกฎที่กำหนด
    │       │                        │
    │       ▼                        ▼
    └── response                 response
```

> 💡 Deploy ได้ทันทีโดยไม่ต้องมี trained model — เมื่อ model พร้อม แค่วางไฟล์ `.onnx` ใน `models/` → auto switch

### 4.4 Backward Compatibility — Re-export Pattern

ไฟล์เดิมใน `core/engines/`, `core/schemas/` ยัง import ได้เหมือนเดิม
เพราะเปลี่ยนเป็น re-export:

```python
# core/engines/fraud_engine.py (re-export)
from modules.fraud.engine import FraudEngine  # logic จริงอยู่ใน modules/
```

Code เดิมและ training scripts ไม่ต้องแก้ไข

---

## 5. 🤖 AI Modules

### 🔍 Fraud Detection — ตรวจจับการฉ้อฉล

| รายการ | รายละเอียด |
|--------|-----------|
| Endpoint | `POST /api/v1/fraud/score` |
| Input | ข้อมูล claim (13 fields) |
| Output | score 0-100, risk_level, flags |
| Mode | ONNX / Rule-based (5 กฎ) |

กฎที่ใช้ (rule-based mode):

| กฎ | เงื่อนไข | คะแนน |
|----|---------|------|
| ซื้อแล้วเคลมเร็ว | < 14 วัน | +25 |
| เคลมกลางดึก | 00:00-05:00 | +15 |
| เคลมบ่อย | >= 3 ครั้ง/6 เดือน | +20 |
| ค่าซ่อมสูงผิดปกติ | claim/repair > 3x | +25 |
| เกิดเหตุซ้ำที่เดิม | >= 3 ครั้ง | +15 |

### 💰 Premium Pricing — คำนวณเบี้ยประกัน

| รายการ | รายละเอียด |
|--------|-----------|
| Endpoint | `POST /api/v1/pricing/predict` |
| Input | ข้อมูลรถ + ลูกค้า (11 fields) |
| Output | predicted_premium, confidence, factors |
| Mode | ONNX / Heuristic (5 ปัจจัย) |

สูตร (heuristic mode):

```
เบี้ย = baseline × อายุรถ × เครื่องยนต์ × อายุคนขับ × ประสบการณ์ × ประวัติเคลม
```

Baseline (บาท): type1=18,000 / type2+=12,000 / type2=10,000 / type3+=8,000 / type3=6,000 / cmi=645.21

### 📄 Document OCR — อ่านเอกสาร

| รายการ | รายละเอียด |
|--------|-----------|
| Endpoint | `POST /api/v1/ocr/read` |
| Input | base64 image + document_type |
| Output | full_text, regions (bbox + confidence), extracted_fields |
| Mode | PaddleOCR / Stub |

รองรับเอกสาร:

| ประเภท | ค่า document_type | Field Extraction |
|--------|------------------|-----------------|
| บัตรประชาชน | `id_card` | id_number |
| ใบขับขี่ | `driving_license` | (planned) |
| ทะเบียนรถ | `vehicle_registration` | (planned) |
| ทั่วไป | `general` | raw text only |

ติดตั้ง PaddleOCR (optional):
```bash
uv pip install -e ".[ocr]"
```

---

## 6. 🛠 Tech Stack

| หมวด | เทคโนโลยี | เหตุผล |
|------|----------|--------|
| Language | **Python 3.12** | Ecosystem ML ใหญ่สุด |
| API Framework | **FastAPI** | async, auto docs, Pydantic v2 |
| Package Manager | **UV** | เร็วกว่า pip 10-100x |
| Data Processing | **Polars** | เร็วกว่า Pandas, memory efficient |
| Classical ML | **scikit-learn, XGBoost, LightGBM** | มาตรฐานอุตสาหกรรม |
| Model Serving | **ONNX Runtime** | vendor-neutral, cross-language |
| OCR | **PaddleOCR** | Thai + English, ฟรี, แม่นยำ |
| Experiment Tracking | **MLflow** | track ทุก experiment, compare models |
| Observability | **OpenTelemetry + structlog** | เข้ากับ Go API stack |
| Linter | **Ruff** | เร็วกว่า flake8+black 100x |
| Testing | **pytest** | 19 tests (fraud 7 + pricing 7 + ocr 5) |
| Container | **Docker** (multi-stage, non-root) | K8s ready |

---

## 7. 🚀 Quick Start

### ติดตั้ง

```bash
# ติดตั้ง UV (ถ้ายังไม่มี)
curl -LsSf https://astral.sh/uv/install.sh | sh

# สร้าง venv + install dependencies
uv sync

# (optional) ติดตั้ง OCR
uv pip install -e ".[ocr]"
```

### รัน

```bash
# Copy .env
cp .env.example .env
```

```bash
# Start server (dev mode — auto reload)
uv run uvicorn app.main:create_app --factory --reload --port 8000
```

```bash
# หรือ Docker
docker compose up --build
```

### ทดสอบ

```bash
# รัน unit test ทั้งหมด (19 tests)
uv run pytest -v
```

```bash
# เช็คสุขภาพ
curl http://localhost:8000/healthz
```

---

## 8. 📡 API Reference

### Health

| Method | Path | รายละเอียด |
|--------|------|-----------|
| GET | `/healthz` | Liveness probe → `{"status": "ok"}` |
| GET | `/ready` | Readiness probe → models loaded? |

### Fraud

<details>
<summary><strong>🔍 POST /api/v1/fraud/score</strong></summary>

```bash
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
```

Response:
```json
{
  "claim_id": "CLM-001",
  "score": 85.0,
  "risk_level": "high",
  "flags": ["claim_too_soon_after_purchase", "late_night_claim", "frequent_claims", "repair_cost_anomaly", "repeated_location"],
  "model_version": "v0.1.0-rules"
}
```

</details>

### Pricing

<details>
<summary><strong>💰 POST /api/v1/pricing/predict</strong></summary>

```bash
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

Response:
```json
{
  "predicted_premium": 13176.0,
  "confidence_low": 10540.8,
  "confidence_high": 15811.2,
  "factors": {
    "vehicle_age": 0.91,
    "engine_cc": 1.0,
    "driver_age": 1.0,
    "driving_experience": 0.8,
    "claims_history": 1.0
  },
  "model_version": "v0.1.0-heuristic"
}
```

</details>

### OCR

<details>
<summary><strong>📄 POST /api/v1/ocr/read</strong></summary>

```bash
curl -X POST http://localhost:8000/api/v1/ocr/read \
  -H "Content-Type: application/json" \
  -d '{
    "image_base64": "<base64-encoded-image>",
    "document_type": "id_card",
    "language": "th"
  }'
```

Response:
```json
{
  "document_type": "id_card",
  "full_text": "บัตรประจำตัวประชาชน\n1 2345 67890 12 3\nนาย ทดสอบ ระบบ",
  "regions": [
    {"text": "บัตรประจำตัวประชาชน", "confidence": 0.97, "bbox": [[10,10],[200,10],[200,30],[10,30]]}
  ],
  "extracted_fields": {"id_number": "1234567890123"},
  "model_version": "paddleocr-v2"
}
```

</details>

---

## 9. ➕ เพิ่ม Module ใหม่

เพิ่ม AI module ใหม่ใน **3 ขั้นตอน** (ไม่ต้องแก้ main.py):

### ขั้นตอนที่ 1 — สร้าง folder

```
modules/
└── damage_detection/       ← สร้าง folder ใหม่
    ├── __init__.py
    ├── engine.py
    ├── preprocessor.py
    ├── schema.py
    └── routes.py
```

### ขั้นตอนที่ 2 — implement ABCEngine

```python
# modules/damage_detection/engine.py
from core.base import ABCEngine

class DamageDetectionEngine(ABCEngine):
    @property
    def name(self) -> str:
        return "damage_detection"

    def predict(self, req: DamageRequest) -> DamageResponse:
        # ... logic ...
        pass
```

### ขั้นตอนที่ 3 — สร้าง routes

```python
# modules/damage_detection/routes.py
from fastapi import APIRouter

router = APIRouter(prefix="/damage", tags=["damage_detection"])

@router.post("/detect")
async def detect_damage(req: DamageRequest) -> DamageResponse:
    return engine.predict(req)
```

> ✅ **จบ** — restart server แล้ว module จะ auto-register เป็น `POST /api/v1/damage/detect`

### 🗺 Roadmap — Module ที่วางแผนไว้

| Module | ใช้ทำอะไร | Model Type |
|--------|----------|------------|
| `damage_detection` | ตรวจความเสียหายรถจากรูป | YOLO / CNN |
| `document_verify` | ตรวจสอบเอกสารปลอม | Vision Transformer |
| `claim_triage` | จัดลำดับความสำคัญเคลม | NLP + Classification |
| `customer_risk` | ประเมินความเสี่ยงลูกค้า | Gradient Boosting |

---

## 10. 🧪 Training Pipeline

```bash
# 1. ติดตั้ง training dependencies
uv pip install -e ".[training]"

# 2. EDA ใน Jupyter
jupyter lab training/notebooks/

# 3. Train model
python -m training.train_fraud --data data/claims.csv --output models/fraud_v1.onnx
python -m training.train_pricing --data data/premiums.csv --output models/pricing_v1.onnx

# 4. Track experiments
mlflow ui  # → http://localhost:5000
```

> 💡 เมื่อได้ไฟล์ `.onnx` → วางใน `models/` → engine จะ auto-switch จาก rules เป็น ONNX

---

## 11. 🔗 เชื่อมกับ Go API

```
┌─────────────────┐       HTTP/JSON       ┌─────────────────┐
│   Go API        │──────────────────────▶│  Python AI      │
│   (Fiber)       │◀──────────────────────│  (FastAPI)      │
│                 │                        │                 │
│  port 20000     │                        │  port 8000      │
│                 │                        │                 │
│  adapters/      │                        │  modules/       │
│   external/     │                        │   fraud/        │
│    ml_client.go │                        │   pricing/      │
│                 │                        │   ocr/          │
└─────────────────┘                        └─────────────────┘
```

Go adapter ตัวอย่าง:

```go
type MLClient struct {
    client *httpclient.Client
    url    string
}

func (c *MLClient) ScoreFraud(ctx context.Context, claim FraudInput) (FraudResult, error) {
    return httpclient.Post[FraudResult](ctx, c.client, c.url+"/api/v1/fraud/score", claim)
}
```

---

## 12. 🐳 Deployment

### Docker

```bash
docker build -t anc-ai-engine .
docker run -p 8000:8000 -v ./models:/app/models:ro anc-ai-engine
```

### Docker Compose (local dev)

```bash
docker compose up --build
```

### ร่วมกับ Go API

เพิ่มใน `anc-portal-be-fake/deployments/local/docker-compose.yaml`:

```yaml
ai-engine:
  build: { context: ../../anc-ai-engine }
  ports: ["8000:8000"]
  volumes: ["../../anc-ai-engine/models:/app/models:ro"]
```

### ⚙️ Environment Variables

> ทุกค่ามี prefix `AI_` → เช่น `AI_DEBUG=true`

| ค่า | Default | คำอธิบาย |
|:----|:--------|:-------|
| `AI_DEBUG` | false | เปิด /docs (Swagger) |
| `AI_PORT` | 8000 | Server port |
| `AI_MODEL_DIR` | models | โฟลเดอร์ .onnx |
| `AI_FRAUD_MODEL` | fraud_v1.onnx | ชื่อไฟล์ fraud model |
| `AI_PRICING_MODEL` | pricing_v1.onnx | ชื่อไฟล์ pricing model |
| `AI_CORS_ORIGINS` | ["http://localhost:20000"] | Allow origins |
| `AI_LOG_LEVEL` | INFO | Log level |
| `AI_OTEL_ENABLED` | false | OpenTelemetry on/off |

---

<div align="center">

## 📄 License

MIT © ANC Team

</div>
