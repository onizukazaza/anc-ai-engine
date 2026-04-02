# >> ANC AI Engine — Multi-stage Docker build
# Stage 1: Install dependencies with UV (ultra-fast)
# Stage 2: Slim runtime image

# ── Builder ──────────────────────────────────────────────
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /build
COPY pyproject.toml ./
RUN uv pip install --system --no-cache -r pyproject.toml

# ── Runtime ──────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# >> Security: non-root user
RUN groupadd -r aiuser && useradd -r -g aiuser -d /app -s /sbin/nologin aiuser

WORKDIR /app

# >> Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# >> Copy application code
COPY app/ ./app/
COPY core/ ./core/

# >> Model directory (mount or COPY at build time)
RUN mkdir -p models && chown -R aiuser:aiuser /app

USER aiuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import httpx; httpx.get('http://localhost:8000/healthz').raise_for_status()"]

CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
