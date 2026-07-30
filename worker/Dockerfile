FROM python:3.12-slim AS builder
WORKDIR /build
COPY apps/api/pyproject.toml ./
COPY apps/api/app ./app
RUN pip wheel --no-cache-dir --wheel-dir /wheels .
FROM python:3.12-slim
WORKDIR /app
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/* && rm -rf /wheels && useradd --system --uid 10002 worker
COPY worker /app/worker
ENV PYTHONPATH=/app
USER worker
CMD ["celery","-A","worker.wardrobe_worker.celery_app:celery_app","worker","--loglevel=INFO","--concurrency=2"]
