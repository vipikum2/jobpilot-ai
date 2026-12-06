from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import Base, engine, ensure_schema_compatibility
from app.api import auth, resumes, jobs, matching, applications
from app.models import entities  # noqa: F401
from app.models.preferences import JobSearchPreference, SearchRun  # noqa: F401
from app.api import preferences, activity
from app.services.scheduler import start_scheduler, stop_scheduler

Base.metadata.create_all(bind=engine)
ensure_schema_compatibility()
app = FastAPI(title="JobPilot AI API", version="0.1.0", description="Multi-tenant AI job discovery and application preparation")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for router in [auth.router, resumes.router, jobs.router, matching.router, applications.router, preferences.router, activity.router]: app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
def startup():
    start_scheduler()

@app.on_event("shutdown")
def shutdown():
    stop_scheduler()

@app.get("/health")
def health(): return {"status": "ok", "service": "jobpilot-ai-api"}
