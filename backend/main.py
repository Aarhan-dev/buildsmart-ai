import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, DisconnectionError
from fastapi.staticfiles import StaticFiles
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal, ensure_schema
from backend.app.models import models
from backend.app.seed.seed_data import populate_seed_data

# Import API Routers
from backend.app.api.auth import router as auth_router
from backend.app.api.projects import router as projects_router
from backend.app.api.tasks_milestones import router as tasks_router
from backend.app.api.materials import router as materials_router
from backend.app.api.workers import router as workers_router
from backend.app.api.contractors_vendors import router as stakeholders_router
from backend.app.api.finance import router as finance_router
from backend.app.api.documents_reports import router as site_data_router
from backend.app.api.ai_monitoring import router as ai_monitoring_router
from backend.app.api.analytics_assistant import router as intelligence_router
from backend.app.api.search_dashboard import router as dashboard_router
from backend.app.api.workspace import router as workspace_router
from backend.app.api.audit_logs import router as audit_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("buildsmart")

# Initialize database schema (creates missing tables only; never alters existing ones).
# Guarded so an unreachable/sleeping database does not crash the process on boot:
# previously a DB error here killed the app, so Render kept restarting it and the
# first visitor after inactivity waited until the request timed out.
try:
    ensure_schema()
except Exception as e:  # noqa: BLE001
    logger.error("Database schema check failed at startup (will retry on first request): %s", e.__class__.__name__)

# Seed initial database records
# Seed initial database records
# Disabled temporarily because Supabase uses the existing UUID-based schema.
# with SessionLocal() as db_session:
#     populate_seed_data(db_session)

app = FastAPI(
    title="BuildSmart AI API",
    description="AI-Powered Construction Management & Site Monitoring Platform API",
    version="1.0.0"
)

# CORS Middleware (set CORS_ORIGINS to your Vercel URL(s) in production)
_open_cors = settings.CORS_ORIGINS == ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    # Auth uses Bearer headers, not cookies, so credentials are only needed for explicit origins.
    allow_credentials=not _open_cors,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Workspace payloads are large JSON documents; compress them.
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    return response


@app.exception_handler(OperationalError)
@app.exception_handler(DisconnectionError)
async def database_unavailable_handler(request, exc):
    # Return a clear, retryable error instead of a generic 500 when the DB is waking up.
    logger.error("Database unavailable: %s", exc.__class__.__name__)
    return JSONResponse(
        status_code=503,
        content={"detail": "Database is temporarily unavailable. Please retry in a moment."},
        headers={"Retry-After": "5"},
    )

# Mount static uploads
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_PATH), name="uploads")

# Include Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(projects_router, prefix=settings.API_V1_STR)
app.include_router(tasks_router, prefix=settings.API_V1_STR)
app.include_router(materials_router, prefix=settings.API_V1_STR)
app.include_router(workers_router, prefix=settings.API_V1_STR)
app.include_router(stakeholders_router, prefix=settings.API_V1_STR)
app.include_router(finance_router, prefix=settings.API_V1_STR)
app.include_router(site_data_router, prefix=settings.API_V1_STR)
app.include_router(ai_monitoring_router, prefix=settings.API_V1_STR)
app.include_router(intelligence_router, prefix=settings.API_V1_STR)
app.include_router(dashboard_router, prefix=settings.API_V1_STR)
app.include_router(workspace_router, prefix=settings.API_V1_STR)
app.include_router(audit_router, prefix=settings.API_V1_STR)

@app.get("/health")
def health():
    """Liveness: no database access, answers as soon as the process is up (use as Render health check)."""
    return {"status": "ok"}


@app.get("/health/ready")
def health_ready():
    """Readiness: confirms the database is reachable."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "database": "ok"}
    except Exception as e:  # noqa: BLE001
        logger.error("Readiness check failed: %s", e.__class__.__name__)
        return JSONResponse(status_code=503, content={"status": "degraded", "database": "unavailable"})


@app.get("/")
def root():
    return {
        "service": "BuildSmart AI API",
        "status": "online",
        "version": "1.0.0",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
