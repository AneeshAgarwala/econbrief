"""The API with a new database of synthetic values, for the end-to-end test.

Playwright starts it (frontend/playwright.config.ts). To run it alone, from backend/:
    uv run python -m tests.e2e_server

It always uses its own database, never the one in .env or data/, and cannot call a model.
"""

import os
import tempfile
from datetime import UTC, date, datetime
from pathlib import Path

import uvicorn
from sqlalchemy import select

DATABASE = Path(tempfile.gettempdir()) / "econbrief-e2e.db"
API_PORT = 8123
WEB_ORIGIN = "http://127.0.0.1:3123"
RETRIEVED = datetime(2026, 12, 1, tzinfo=UTC)


def configure() -> None:
    """Set before the app is imported. Environment variables take priority over .env."""
    os.environ["DATABASE_URL"] = f"sqlite:///{DATABASE.as_posix()}"
    os.environ["CORS_ORIGINS"] = f'["{WEB_ORIGIN}"]'
    os.environ["OPENROUTER_API_KEY"] = ""


def periods(frequency: str) -> list[date]:
    months = [date(y, m, 1) for y in range(2016, 2027) for m in range(1, 13)]
    step = 3 if frequency == "Q" else 1
    return [m for m in months[::step] if m <= date(2026, 9, 1)]


def seed() -> None:
    """Every series in the catalogue, with values that rise and fall in a fixed pattern."""
    from app.db import Base, make_engine, make_session_factory
    from app.models import Series
    from app.services.catalogue_sync import sync_catalogue
    from tests.conftest import store_values

    engine = make_engine()
    Base.metadata.create_all(engine)
    with make_session_factory(engine).begin() as session:
        sync_catalogue(session)
        session.flush()
        for series in session.scalars(select(Series)).all():
            base = 2 if series.unit.startswith("%") else 100
            values = [
                (p, f"{base + (i % 8) / 4:.2f}") for i, p in enumerate(periods(series.frequency))
            ]
            store_values(session, series.id, values, RETRIEVED, decimals=2)
    engine.dispose()


def main() -> None:
    configure()
    DATABASE.unlink(missing_ok=True)
    seed()
    uvicorn.run("app.main:app", host="127.0.0.1", port=API_PORT, log_level="warning")


if __name__ == "__main__":
    main()
