FROM python:3.11-slim

WORKDIR /app

# Зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Код приложения
COPY scripts/ ./scripts/
COPY examples/ ./examples/

# Healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
HEALTHCHECK --interval=15s --timeout=5s --retries=3 CMD curl -f http://localhost:8080/health || exit 1

EXPOSE 8080

CMD ["python", "scripts/metrics_collector.py", "--port", "8080", "--interval", "60"]
