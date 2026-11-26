from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.core.config import settings
from app.core.database import Base, engine
from app.models import event as _event_models

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SignalDesk API",
    version="1.0.0",
    description="AI-Powered Event Intelligence & Monitoring Platform for Bengaluru",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1", tags=["SignalDesk v1"])


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
    }