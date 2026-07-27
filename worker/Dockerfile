FROM python:3.12-slim
WORKDIR /app
COPY apps/api /app/api
RUN pip install --no-cache-dir /app/api
COPY worker /app/worker
ENV PYTHONPATH=/app/api:/app
CMD ["celery","-A","worker.wardrobe_worker.celery_app:celery_app","worker","--loglevel=INFO","--concurrency=2"]
