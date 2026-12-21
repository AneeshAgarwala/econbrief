from collections.abc import Callable, Iterator
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401  (registers tables)
from app.db import Base, make_engine, make_session_factory
from app.models import IngestionRun
from app.services.catalogue_sync import sync_catalogue
from app.services.ingest.store import store_series
from app.services.ingest.types import ParsedObservation, ParsedSeries

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    eng = make_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def factory(engine: Engine) -> sessionmaker[Session]:
    return make_session_factory(engine)


@pytest.fixture
def seeded_factory(factory: sessionmaker[Session]) -> sessionmaker[Session]:
    with factory.begin() as session:
        sync_catalogue(session)
    return factory


Handler = Callable[[httpx.Request], httpx.Response]


def routes_transport(routes: dict[str, str | int]) -> httpx.MockTransport:
    """Serve fixture text (or an HTTP status) for requests whose URL contains a route key."""

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        for fragment, body in routes.items():
            if fragment in url:
                if isinstance(body, int):
                    return httpx.Response(body)
                return httpx.Response(200, content=body.encode("utf-8"))
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def store_values(
    session: Session,
    series_id: str,
    values: list[tuple[date, str]],
    retrieved_at: datetime,
    published: date | None = None,
    decimals: int | None = 1,
) -> None:
    """Store synthetic observations for a series as one ingestion run and release."""
    run = IngestionRun(started_at=retrieved_at, status="running")
    session.add(run)
    session.flush()
    store_series(
        session,
        series_id=series_id,
        parsed=ParsedSeries(
            key="k",
            frequency="M",
            unit="PCT",
            source_published=published,
            observations=[ParsedObservation(p, Decimal(v), decimals) for p, v in values],
        ),
        run_id=run.id,
        retrieved_at=retrieved_at,
    )
