FROM python:3.12-slim

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="fraud-ml-service" \
      org.opencontainers.image.description="Flask + scikit-learn fraud inference microservice (Random Forest, Saabas explainability)" \
      org.opencontainers.image.version="${APP_VERSION}"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY models ./models
COPY test_payload.json test_payload_fraud.json test_pipeline.py ./

RUN useradd --system --uid 10001 mlsvc && chown -R mlsvc /app
USER mlsvc

ENV MODEL_PATH=/app/models/model_bundle.joblib

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "--timeout", "120", "app:app"]
