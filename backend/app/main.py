"""FastAPI application factory."""

import logging
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.briefs import router as briefs_router
from app.api.catalogue import router as catalogue_router
from app.api.compare import router as compare_router
from app.api.comparisons import router as comparisons_router
from app.api.health import router as health_router
from app.api.series import router as series_router
from app.config import get_settings

# Data changes at most once per release day. Short, so that an ingestion shows up quickly.
CACHE_CONTROL = "private, max-age=60"


async def _cache_data(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Let the browser reuse data responses briefly (Architecture.md §6)."""
    response = await call_next(request)
    if request.url.path.startswith("/briefs"):  # edited by the user, so always current
        response.headers["Cache-Control"] = "no-store"
    elif response.status_code == 200 and request.url.path != "/health":
        response.headers.setdefault("Cache-Control", CACHE_CONTROL)
    return response


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()
    logging.getLogger("app").setLevel(settings.log_level.upper())
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.middleware("http")(_cache_data)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    app.include_router(health_router)
    app.include_router(catalogue_router)
    app.include_router(series_router)
    app.include_router(comparisons_router)
    app.include_router(compare_router)
    app.include_router(briefs_router)
    return app


app = create_app()
