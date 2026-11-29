# ForgePulse API · LightGBM CPU'da çalışır, GPU gerekmez
FROM python:3.12-slim

# LightGBM OpenMP çalışma zamanı kütüphanesi
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.12.17 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY simulator/ simulator/
COPY ml/ ml/
COPY backend/ backend/
COPY docker/api-entrypoint.sh /usr/local/bin/api-entrypoint
RUN chmod +x /usr/local/bin/api-entrypoint && useradd --create-home --uid 10001 app \
    && mkdir -p /app/data /app/models && chown -R app:app /app/data /app/models
USER app

EXPOSE 8000
ENTRYPOINT ["api-entrypoint"]
