FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

WORKDIR /app
RUN useradd --create-home --shell /bin/bash proofa11y && chown -R proofa11y:proofa11y /app

COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/api apps/api
COPY apps/worker apps/worker
COPY apps/demo-targets apps/demo-targets
COPY ai ai
COPY database database

RUN pip install --no-cache-dir -e "apps/api" && chown -R proofa11y:proofa11y /app
USER proofa11y

EXPOSE 8000
CMD ["sh", "-c", "uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
