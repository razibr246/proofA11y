FROM mcr.microsoft.com/playwright/python:v1.49.1-noble

WORKDIR /worker
RUN useradd --create-home --shell /bin/bash sandbox && chown -R sandbox:sandbox /worker

COPY apps/worker apps/worker
COPY apps/api/core/oklch_solver.py apps/api/core/oklch_solver.py

RUN pip install --no-cache-dir playwright redis arq pydantic

USER sandbox
CMD ["python", "-m", "apps.worker.auditor"]
