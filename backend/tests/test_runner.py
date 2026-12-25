from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import IngestionRun, Series
from app.services import catalogue_data as cat
from app.services.ingest import abs as abs_source
from app.services.ingest import runner
from app.services.ingest.fetch import FetchError, fetch_text, make_client
from app.services.ingest.runner import RunSummary, run_ingestion, select_series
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


LF = "ABS,LF/M13.3.1599.20.AUS.M"
HEADER = "FREQ,TIME_PERIOD,OBS_VALUE,UNIT_MEASURE,UNIT_MULT,DECIMALS\n"


def _run(factory: sessionmaker[Session], transport: httpx.MockTransport) -> RunSummary:
    with make_client(transport) as client:
        return run_ingestion(factory, client, select_series(series_ids=IDS), clock=clock)


def _lf(*values: str) -> str:
    rows = [f"M,2026-{m:02},{v},PCT,0,1\n" for m, v in enumerate(values, start=1)]
    return HEADER + "".join(rows)


@pytest.mark.parametrize(
    "body", [b"\x96\xff not text", (HEADER + "M,2026-10,4.8,PCT,0,x\n").encode()]
)
def test_malformed_file_fails_only_its_series(factory: sessionmaker[Session], body: bytes) -> None:
    others = routes_transport(ROUTES)

    def handler(request: httpx.Request) -> httpx.Response:
        if LF in str(request.url):
            return httpx.Response(200, content=body)
        return others.handle_request(request)

    summary = _run(factory, httpx.MockTransport(handler))
    assert (summary.status, summary.series_failed) == ("partial", 1)
    assert "unemployment-rate-sa" in summary.errors[0]
    assert summary.rows_added > 0


def test_unexpected_errors_are_contained(
    factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*args: object) -> None:
        raise KeyError("surprise")

    monkeypatch.setattr(abs_source, "parse_series_csv", broken)
    summary = _run(factory, routes_transport(ROUTES))
    assert (summary.status, summary.series_failed) == ("partial", 2)
    assert "KeyError" in summary.errors[0]

    monkeypatch.setattr(runner, "validate", broken)
    assert _run(factory, routes_transport(ROUTES)).status == "failed"


def test_interrupted_run_is_closed(
    factory: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupt(*args: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(runner, "validate", interrupt)
    with pytest.raises(KeyboardInterrupt):
        _run(factory, routes_transport(ROUTES))
    with factory() as s:
        run = s.scalars(select(IngestionRun)).one()
        assert run.status == "failed" and "stopped before it finished" in run.errors


def test_check_time_moves_even_when_nothing_changed(factory: sessionmaker[Session]) -> None:
    _run(factory, routes_transport(ROUTES))
    later = datetime(2026, 12, 21, tzinfo=UTC)
    with make_client(routes_transport(ROUTES)) as client:
        run_ingestion(factory, client, select_series(series_ids=IDS), clock=lambda: later)
    with factory() as s:
        series = s.get_one(Series, "cash-rate-target-m")
        assert series.last_checked_at == later.replace(tzinfo=None)
        assert s.get_one(Series, "gdp-real-qq-sa").last_checked_at is None


def test_withdrawals_and_large_revisions_are_reported(factory: sessionmaker[Session]) -> None:
    def run(*values: str) -> RunSummary:
        return _run(factory, routes_transport({**ROUTES, LF: _lf(*values)}))

    run("4.0", "4.1", "4.2", "4.3", "4.4", "4.5")
    summary = run("4.0", "4.1", "4.2", "4.3", "6.4")
    assert summary.status == "success"
    assert any("withdrew 1 stored periods" in w for w in summary.warnings)
    assert any("large revision, 2026-05-01: 4.4 is now 6.4" in w for w in summary.warnings)
    assert not any("large" in w for w in run("4.0", "4.1", "4.2", "4.3", "6.5").warnings)

    # Losing most of the history looks like a broken source, so nothing is stored.
    cut = run("4.0", "4.1", "4.2", "4.3", "6.5", "4.5", "4.6", "4.7", "4.8")
    assert cut.status == "success"
    broken = run("4.0")
    assert broken.status == "partial"
    assert "Nothing was stored" in broken.errors[0]
