from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import IngestionRun
from app.services import catalogue_data as cat
from app.services.ingest.fetch import FetchError, fetch_text, make_client
from app.services.ingest.runner import run_ingestion, select_series
from tests.conftest import fixture_text, routes_transport

IDS = {"unemployment-rate-sa", "cpi-trimmed-mean-yy-q", "cash-rate-target-m", "bank-bill-90d-m"}

ROUTES: dict[str, str | int] = {
    "ABS,LF/M13.3.1599.20.AUS.M": fixture_text("abs_lf_unemployment_sa.csv"),
    "ABS,CPI_Q/3.999902.20.50.Q": fixture_text("abs_cpiq_trimmed_mean_yy.csv"),
    "f1.1-data.csv": fixture_text("rba_f1.1_sample.csv"),
}


def clock() -> datetime:
    return datetime(2026, 12, 18, tzinfo=UTC)


def test_select_series_filters() -> None:
    assert len(select_series()) == len(cat.all_series())
    assert all(s.source_id == "RBA" for s in select_series("RBA"))
    assert {s.id for s in select_series(series_ids=IDS)} == IDS
    with pytest.raises(ValueError, match="Unknown series"):
        select_series(series_ids={"nope"})


def test_successful_run_then_idempotent_rerun(factory: sessionmaker[Session]) -> None:
    series = select_series(series_ids=IDS)
    with make_client(routes_transport(ROUTES)) as client:
        first = run_ingestion(factory, client, series, clock=clock)
        second = run_ingestion(factory, client, series, clock=clock)
    assert first.status == "success"
    assert first.series_attempted == 4
    assert first.rows_added > 0
    assert (second.rows_added, second.rows_revised) == (0, 0)
    with factory() as s:
        runs = s.scalars(select(IngestionRun).order_by(IngestionRun.id)).all()
        assert [r.status for r in runs] == ["success", "success"]
        assert runs[0].finished_at is not None


def test_partial_run_records_errors(factory: sessionmaker[Session]) -> None:
    routes = {k: v for k, v in ROUTES.items() if "CPI_Q" not in k}
    routes["ABS,CPI_Q"] = 404
    series = select_series(series_ids=IDS)
    with make_client(routes_transport(routes)) as client:
        summary = run_ingestion(factory, client, series, clock=clock)
    assert summary.status == "partial"
    assert summary.series_failed == 1
    assert "cpi-trimmed-mean-yy-q" in summary.errors[0]


def test_validation_failure_blocks_series(factory: sessionmaker[Session]) -> None:
    # Serve the unemployment fixture for a series that expects thousands of persons.
    routes: dict[str, str | int] = {
        "ABS,LF/M3.3.1599.20.AUS.M": fixture_text("abs_lf_unemployment_sa.csv")
    }
    with make_client(routes_transport(routes)) as client:
        summary = run_ingestion(
            factory, client, select_series(series_ids={"employment-sa"}), clock=clock
        )
    assert summary.status == "failed"
    assert "unit" in summary.errors[0]


def test_rba_table_failure_fails_all_its_series(factory: sessionmaker[Session]) -> None:
    with make_client(routes_transport({})) as client:
        summary = run_ingestion(
            factory,
            client,
            select_series(series_ids={"cash-rate-target-m", "bank-bill-90d-m"}),
            clock=clock,
        )
    assert summary.series_failed == 2


def test_fetch_retries_transient_errors() -> None:
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("boom")
        if calls["n"] == 2:
            return httpx.Response(503)
        return httpx.Response(200, content=b"\xef\xbb\xbfok")

    with make_client(httpx.MockTransport(handler)) as client:
        assert fetch_text(client, "https://x", backoff_seconds=0) == "ok"
    assert calls["n"] == 3


def test_fetch_gives_up() -> None:
    unavailable = httpx.MockTransport(lambda r: httpx.Response(503))
    with make_client(unavailable) as client, pytest.raises(FetchError, match="after 2 attempts"):
        fetch_text(client, "https://x", attempts=2, backoff_seconds=0)
    not_found = httpx.MockTransport(lambda r: httpx.Response(404))
    with make_client(not_found) as client, pytest.raises(FetchError, match="HTTP 404"):
        fetch_text(client, "https://x", backoff_seconds=0)
