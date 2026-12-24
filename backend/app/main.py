"""FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.catalogue import router as catalogue_router
from app.api.compare import router as compare_router
from app.api.comparisons import router as comparisons_router
from app.api.health import router as health_router
from app.api.series import router as series_router
from app.config import get_settings


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.include_router(health_router)
    app.include_router(catalogue_router)
    app.include_router(series_router)
    app.include_router(comparisons_router)
    app.include_router(compare_router)
    return app


app = create_app()
