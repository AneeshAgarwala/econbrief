
from fastapi import FastAPI

from backend.app.api.abs import router as abs_router

from backend.app.api.database import router as database_router

from backend.app.api.data_sources import router as data_sources_router

app = FastAPI(
    title="EconBrief API",
    description="Economic Research Intelligence Platform",
    version="0.2.0"
)


app.include_router(
    abs_router,
    prefix="/api/v1/abs",
    tags=["ABS Data"]
)


@app.get("/")
def home():
    return {
        "message": "Welcome to EconBrief"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

app.include_router(
    database_router,
    prefix="/api/v1/database",
    tags=["Database"]
)

app.include_router(
    data_sources_router,
    prefix="/api/v1/sources",
    tags=["Data Sources"]
)