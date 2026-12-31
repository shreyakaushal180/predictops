
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install the project and its ML dependencies.
COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY ml/ ./ml/

RUN pip install --upgrade pip \
    && pip install ".[ml]"

# Include MLflow model artifacts at their recorded path.
COPY mlruns/ /C:/Users/LENOVO/predictops/mlruns/
COPY mlflow.db /app/mlflow.db

# Runtime directories and scripts.
COPY scripts/ ./scripts/

EXPOSE 8000

CMD ["uvicorn", "predictops.main:app", "--host", "0.0.0.0", "--port", "8000"]
