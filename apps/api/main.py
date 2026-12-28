from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from apps.api.core.config import ROOT_DIR, get_settings
from apps.api.core.database import AsyncSessionLocal, init_db
from apps.api.core.seed import seed_demo_accounts
from apps.api.routes import approvals, auth, dashboard, scans, solver


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_demo_accounts(session)
    yield


settings = get_settings()

app = FastAPI(
    title="ProofA11y API",
    version="0.1.0",
    description="Browser-verified, zero-overlay web accessibility remediation platform API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount the two live, deliberately broken HTML Demo Target Sites
demo_targets_dir = ROOT_DIR / "apps" / "demo-targets"
if demo_targets_dir.exists():
    app.mount("/demo-targets", StaticFiles(directory=str(demo_targets_dir), html=True), name="demo-targets")

# Versioned REST API (v1)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(scans.router, prefix="/api/v1")
app.include_router(solver.router, prefix="/api/v1")
app.include_router(approvals.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")


@app.get("/healthz", tags=["health"])
async def healthz():
    return {"status": "ok", "service": "proofa11y-api"}


@app.get("/readyz", tags=["health"])
async def readyz():
    storage = Path(settings.local_storage_dir)
    storage.mkdir(parents=True, exist_ok=True)
    return {
        "status": "ready",
        "database_backend": "postgresql" if settings.is_postgres else "sqlite",
        "emergency_kill_switch": settings.emergency_kill_switch,
    }
