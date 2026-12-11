import logging
import re
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, DisconnectionError
from backend.app.core.clock import use_zone
from backend.app.core.permissions import use_org
from backend.app.core.config import settings
from backend.app.core.database import engine, ensure_schema
from backend.app.models import models

# Import API Routers
from backend.app.api.business import router as business_router
from backend.app.api.insights import router as insights_router
from backend.app.api.organisations import router as organisations_router
from backend.app.api.auth import router as auth_router
from backend.app.api.auth_links import router as auth_links_router
from backend.app.api.projects import router as projects_router
from backend.app.api.cameras import router as cameras_router
from backend.app.api.media import router as media_router
from backend.app.api.violations import router as violations_router
from backend.app.api.safety_ops import router as safety_router
from backend.app.api.documents_reports import router as documents_router
from backend.app.services import cctv, jobs
from backend.app.services.email_service import missing_settings, using_testing_sender

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("buildsmart")


class HideFileLinks(logging.Filter):
    """A signed file link works for anyone holding it until it expires, so it must not be readable in the access log."""
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple("/api/media/[signed link]" if isinstance(a, str) and a.startswith("/api/media/ey") else a for a in record.args)
        return True


logging.getLogger("uvicorn.access").addFilter(HideFileLinks())

# Initialize database schema (creates missing tables only; never alters existing ones).
# Guarded so an unreachable/sleeping database does not crash the process on boot:
# previously a DB error here killed the app, so Render kept restarting it and the
# first visitor after inactivity waited until the request timed out.
try:
    ensure_schema()
except Exception as e:  # noqa: BLE001
    logger.error("Database schema check failed at startup (will retry on first request): %s", e.__class__.__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.AUTH_PROVIDER == "firebase":
        logger.info("Accounts use Firebase. Invitation emails still use the email provider.")
    elif missing := missing_settings():
        logger.error("Sign-up and password reset will not work: email is not set up, missing: %s", ", ".join(missing))
    elif using_testing_sender():
        logger.warning("Email uses Resend's testing sender: only the Resend account's own address receives anything. Verify a domain before inviting people.")
    jobs.start()
    threading.Thread(target=_resume_cameras, daemon=True).start()
    yield
    cctv.stop_all()
    jobs.stop()


def _resume_cameras() -> None:
    try:
        cctv.resume_all()
    except Exception as e:  # noqa: BLE001
        logger.warning("Camera monitoring could not be resumed: %s", e.__class__.__name__)


app = FastAPI(
    title="SafeSite 360 API",
    description="Construction safety monitoring by BuildSmart",
    version="3.0.0",
    lifespan=lifespan,
    # The interactive docs describe every route; keep them off the public production host.
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)

# CORS Middleware (set CORS_ORIGINS to your Vercel URL(s) in production)
_open_cors = settings.CORS_ORIGINS == ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    # Auth uses Bearer headers, not cookies, so credentials are only needed for explicit origins.
    allow_credentials=not _open_cors,
    allow_methods=["*"],
    allow_headers=["*"],
    max_age=7200,
)

# Workspace payloads are large JSON documents; compress them.
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def security_headers(request, call_next):
    use_zone(request.headers.get("x-time-zone"))
    use_org(request.headers.get("x-org"))
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    if settings.is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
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

for api_router in (auth_router, auth_links_router, projects_router, cameras_router, media_router, violations_router, safety_router,
                   documents_router, organisations_router, business_router, insights_router):
    app.include_router(api_router, prefix=settings.API_V1_STR)


def origin_allowed(origin: str) -> bool:
    return _open_cors or origin in settings.CORS_ORIGINS or bool(
        settings.CORS_ORIGIN_REGEX and re.fullmatch(settings.CORS_ORIGIN_REGEX, origin))


@app.get("/health")
def health(request: Request, response: Response):
    """
    Liveness: no database access, answers as soon as the process is up (use as Render health check).

    Readable from any website, unlike the rest of the API, so a page at an address that is not
    allowed can tell its visitor so. A browser reports that case exactly like a server that is down.
    """
    response.headers["Access-Control-Allow-Origin"] = "*"
    origin = request.headers.get("origin")
    if origin and not origin_allowed(origin):
        return {"status": "ok", "origin_allowed": False, "app_url": settings.APP_URL or None}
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
        "service": "SafeSite 360 API",
        "status": "online",
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
