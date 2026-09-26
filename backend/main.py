import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.app.core.config import settings
from backend.app.core.database import engine, Base, SessionLocal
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

# Initialize database schema
Base.metadata.create_all(bind=engine)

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

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
