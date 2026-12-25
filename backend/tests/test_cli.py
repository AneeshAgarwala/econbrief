from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal

import httpx
import pytest
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, sessionmaker

from app import ingest, spotcheck
from app.models import IngestionRun, Series
from app.services.ingest import fetch
from app.services.ingest.store import store_series
from app.services.ingest.types import ParsedObservation, ParsedSeries
from tests.conftest import fixture_text, routes_transport

ROUTES: dict[str, str | int] = {
    "ABS,LF/M13.3.1599.20.AUS.M?format=csvfile": fixture_text("abs_lf_unemployment_sa.csv"),
    "f1.1-data.csv": fixture_text("rba_f1.1_sample.csv"),
}


@pytest.fixture
def wired(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    """Point the CLI modules at the test database and the fixture transport."""
    for module in (ingest, spotcheck):
        monkeypatch.setattr(module, "make_engine", lambda: engine)
    real_make_client = fetch.make_client
    for module in (ingest, spotcheck):
        monkeypatch.setattr(
            module, "make_client", lambda: real_make_client(routes_transport(ROUTES))
        )
    from app.db import make_session_factory

    yield make_session_factory(engine)


def test_ingest_cli_runs_and_reports(
    wired: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert ingest.main(["--series", "unemployment-rate-sa", "cash-rate-target-m"]) == 0
    assert "success" in capsys.readouterr().out
    assert ingest.main(["--last-run"]) == 0
    out = capsys.readouterr().out
    assert "Last run #1: success" in out
    assert "Last fully successful run: #1" in out


def test_ingest_cli_failure_exit_code(
    wired: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert ingest.main(["--series", "gdp-real-qq-sa"]) == 1  # no fixture route: 404
    assert "ERROR gdp-real-qq-sa" in capsys.readouterr().out
    assert ingest.main(["--last-run"]) == 0
    assert "Errors:" in capsys.readouterr().out


def test_ingest_cli_last_run_when_empty(
    wired: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert ingest.main(["--last-run"]) == 0
    assert "No ingestion runs yet" in capsys.readouterr().out


def test_ingest_cli_rejects_unknown_series(wired: sessionmaker[Session]) -> None:
    with pytest.raises(SystemExit):
        ingest.main(["--series", "nope"])


def test_spotcheck_match_mismatch_missing_and_error(
    wired: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.services import catalogue_data as cat
    from app.services.ingest.runner import run_ingestion, select_series

    labelled = (
        "STRUCTURE,STRUCTURE_ID,FREQ,TIME_PERIOD,OBS_VALUE\n"
        "DATAFLOW,ABS:LF(1.0.0),M,2026-11,4.83083193\n"
    )
    routes = dict(ROUTES)
    routes["lastNObservations=8"] = labelled
    series = select_series(
        series_ids={"unemployment-rate-sa", "cash-rate-target-m", "bank-bill-90d-m"}
    )
    with fetch.make_client(routes_transport(routes)) as client:
        run_ingestion(wired, client, series[:2])
        # Store a wrong latest value for bank bills so the check reports a mismatch.
        with wired.begin() as s:
            run = IngestionRun(started_at=datetime.now(UTC), status="success")
            s.add(run)
            s.flush()
            store_series(
                s,
                series_id="bank-bill-90d-m",
                parsed=ParsedSeries(
                    key="FIRMMBAB90",
                    frequency="M",
                    unit="Per cent",
                    observations=[ParsedObservation(date(2026, 11, 1), Decimal("9.99"))],
                ),
                run_id=run.id,
                retrieved_at=datetime.now(UTC),
            )
        gdp = next(s for _, s in cat.all_series() if s.id == "gdp-real-qq-sa")
        results = spotcheck.check_all(wired, client, [*series, gdp])
    status = {r.series_id: r.status for r in results}
    assert status == {
        "unemployment-rate-sa": "match",
        "cash-rate-target-m": "match",
        "bank-bill-90d-m": "mismatch",
        "gdp-real-qq-sa": "missing",
    }

    def broken(client: httpx.Client, spec: cat.SeriesDef) -> dict[date, Decimal]:
        raise fetch.FetchError("down")

    monkeypatch.setattr(spotcheck, "abs_latest", broken)
    with fetch.make_client(routes_transport(routes)) as client:
        results = spotcheck.check_all(wired, client, series[:1])
    assert results[0].status == "error"


def test_spotcheck_reports_an_older_revision_and_a_missing_period() -> None:
    a, b, c = date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1)
    one, two = Decimal("1.0"), Decimal("2.0")

    assert spotcheck.compare({a: two, b: one, c: one}, {b: one, c: one})[0]  # a is not checked
    matches, detail = spotcheck.compare({b: one, c: one}, {b: two, c: one})
    assert not matches and detail == "2026-02-01: stored 1.0, published 2.0"
    matches, detail = spotcheck.compare({b: one}, {b: one, c: one})
    assert not matches and detail == "2026-03-01: stored nothing, published 1.0"


def test_spotcheck_main_exit_code(
    wired: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert spotcheck.main() == 1  # nothing ingested: every series is missing
    assert "series match the published source" in capsys.readouterr().out


def test_catalogue_only_updates_names_without_a_run(
    wired: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    assert ingest.main(["--catalogue-only"]) == 0
    assert "Catalogue updated" in capsys.readouterr().out
    with wired() as s:
        assert s.get(Series, "unemployment-rate-sa") is not None
        assert s.scalars(select(IngestionRun)).first() is None
