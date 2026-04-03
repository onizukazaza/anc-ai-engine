# =============================================================================
# Dockerfile — ANC AI Engine
# =============================================================================
#
# Multi-stage build (2 ขั้นตอน):
#   Stage 1 (builder)  → ติดตั้ง dependencies ด้วย UV (เร็วมาก)
#   Stage 2 (runtime)  → image เล็ก, มีแค่โค้ด + packages
#
# ผลลัพธ์: image ขนาดเล็ก (ไม่มี build tools ติดมา), ปลอดภัย (non-root)
# =============================================================================


# ── Stage 1: Builder (ติดตั้ง dependencies) ──────────────
FROM python:3.12-slim AS builder

# คัดลอก UV มาจาก official image (เร็วกว่า pip 10 เท่า)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /build
COPY pyproject.toml ./

# ติดตั้ง packages ทั้งหมดจาก pyproject.toml
RUN uv pip install --system --no-cache -r pyproject.toml


# ── Stage 2: Runtime (ตัวรันจริง) ────────────────────
FROM python:3.12-slim AS runtime

# Step 1: สร้าง user ที่ไม่ใช่ root (ปลอดภัย)
RUN groupadd -r aiuser && useradd -r -g aiuser -d /app -s /sbin/nologin aiuser

WORKDIR /app

# Step 2: คัดลอก packages ที่ติดตั้งแล้วจาก builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Step 3: คัดลอกโค้ดแอป
COPY app/ ./app/
COPY core/ ./core/
COPY modules/ ./modules/

# Step 4: สร้างโฟลเดอร์ model (จะ mount หรือ COPY ตอน build)
RUN mkdir -p models && chown -R aiuser:aiuser /app

# Step 5: สลับไป user ที่ไม่ใช่ root
USER aiuser

EXPOSE 8000

# Step 6: Health check (เช็คว่า app พร้อมใช้งาน)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import httpx; httpx.get('http://localhost:8000/healthz').raise_for_status()"]

# Step 7: สั่งรัน FastAPI (ผ่าน uvicorn)
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
