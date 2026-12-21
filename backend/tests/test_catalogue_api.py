"""Catalogue endpoints (DISC-1 to DISC-3), against a test database.

Observation values here are synthetic test inputs, not published figures.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.models import IngestionRun
from app.services.catalogue import display_value, period_label
from app.services.catalogue_data import INDICATORS, SEARCH_KEYWORDS
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.ingest.store import store_series
from app.services.ingest.types import ParsedObservation, ParsedSeries

FIRST = datetime(2026, 12, 1, tzinfo=UTC)
SECOND = datetime(2026, 12, 18, tzinfo=UTC)


def _store(
    session: Session,
    series_id: str,
    values: list[tuple[date, str]],
    retrieved_at: datetime,
    published: date | None = None,
) -> None:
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
            observations=[ParsedObservation(p, Decimal(v), 1) for p, v in values],
        ),
        run_id=run.id,
        retrieved_at=retrieved_at,
    )


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        _store(s, "unemployment-rate-sa", [(date(2026, 1, 1), "4.1")], FIRST)
        # A revision of January plus a new month, in a later release.
        _store(
            s,
            "unemployment-rate-sa",
            [(date(2026, 1, 1), "4.0"), (date(2026, 2, 1), "4.3")],
            SECOND,
            published=date(2026, 12, 17),
        )
        _store(s, "cash-rate-target-m", [(date(2026, 11, 1), "3.60")], SECOND)

    def override() -> Iterator[Session]:
        with seeded_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)


def test_themes_listed_in_order_with_counts(client: TestClient) -> None:
    body = client.get("/themes").json()

    assert [t["id"] for t in body] == ["inflation", "labour", "growth", "rates"]
    expected = {t: sum(1 for i in INDICATORS if i.theme_id == t) for t in ("labour", "rates")}
    counts = {t["id"]: t["indicator_count"] for t in body}
    assert counts["labour"] == expected["labour"]
    assert counts["rates"] == expected["rates"]


def test_theme_lists_indicators_with_latest_current_value(client: TestClient) -> None:
    body = client.get("/themes/labour").json()

    assert body["name"] == "Employment and the labour market"
    by_id = {i["id"]: i for i in body["indicators"]}
    latest = by_id["unemployment-rate"]["latest"]
    assert latest["series_id"] == "unemployment-rate-sa"
    assert latest["value"] == "4.3"
    assert latest["display_value"] == "4.3"
    assert latest["period_start"] == "2026-02-01"
    assert latest["period_label"] == "February 2026"
    assert latest["seasonal_adjustment"] == "Seasonally adjusted"
    assert by_id["employment"]["latest"] is None


def test_latest_value_keeps_exact_decimal_text(client: TestClient) -> None:
    body = client.get("/themes/rates").json()
    latest = next(i for i in body["indicators"] if i["id"] == "cash-rate-target")["latest"]

    assert latest["value"] == "3.60"


def test_unknown_theme_is_404(client: TestClient) -> None:
    response = client.get("/themes/nope")

    assert response.status_code == 404
    assert "nope" in response.json()["detail"]


def test_indicator_detail_has_provenance_and_default_first(client: TestClient) -> None:
    body = client.get("/indicators/unemployment-rate").json()

    assert body["theme_name"] == "Employment and the labour market"
    first = body["series"][0]
    assert first["id"] == "unemployment-rate-sa"
    assert first["is_default"] is True
    assert sum(s["is_default"] for s in body["series"]) == 1
    assert first["source"]["id"] == "ABS"
    assert first["source_url"] == abs_source.series_url(
        first["source_dataset"], first["source_key"]
    )
    assert first["latest"]["value"] == "4.3"
    assert datetime.fromisoformat(first["last_retrieved_at"]) == SECOND
    assert first["source_published"] == "2026-12-17"
    assert first["release_tag"] == "published-2026-12-17"
    others = body["series"][1:]
    assert all(s["latest"] is None and s["last_retrieved_at"] is None for s in others)


def test_rba_series_links_to_its_table(client: TestClient) -> None:
    body = client.get("/indicators/cash-rate-target").json()
    first = body["series"][0]

    assert first["source"]["id"] == "RBA"
    assert first["source_url"] == rba_source.table_url(first["source_dataset"])


def test_unknown_indicator_is_404(client: TestClient) -> None:
    assert client.get("/indicators/nope").status_code == 404


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("jobs", "job-vacancies"),
        ("JOBS", "unemployment-rate"),
        ("inflation", "cpi-trimmed-mean"),
        ("mortgage", "housing-rate-standard"),
        ("wpi", "wage-price-index"),
        ("bond yield", "govt-bond-10y"),
    ],
)
def test_search_finds_by_name_abbreviation_or_keyword(
    client: TestClient, query: str, expected: str
) -> None:
    body = client.get("/indicators/search", params={"q": query}).json()

    assert expected in [r["id"] for r in body["results"]]


def test_search_ranks_name_matches_first(client: TestClient) -> None:
    results = client.get("/indicators/search", params={"q": "cpi"}).json()["results"]

    assert results[0]["id"] == "cpi-headline"
    assert {r["theme_id"] for r in results} == {"inflation"}


def test_search_requires_every_term(client: TestClient) -> None:
    results = client.get("/indicators/search", params={"q": "cash zzz"}).json()["results"]

    assert results == []


def test_search_rejects_empty_query(client: TestClient) -> None:
    assert client.get("/indicators/search", params={"q": ""}).status_code == 422


def test_search_of_whitespace_returns_nothing(client: TestClient) -> None:
    assert client.get("/indicators/search", params={"q": "   "}).json()["results"] == []


@pytest.mark.parametrize(
    ("period", "frequency", "label"),
    [
        (date(2026, 11, 1), "M", "November 2026"),
        (date(2026, 1, 1), "Q", "March quarter 2026"),
        (date(2026, 7, 1), "Q", "September quarter 2026"),
        (date(2026, 10, 1), "Q", "December quarter 2026"),
    ],
)
def test_period_label(period: date, frequency: str, label: str) -> None:
    assert period_label(period, frequency) == label


def test_every_indicator_has_search_keywords() -> None:
    ids = {i.id for i in INDICATORS}

    assert set(SEARCH_KEYWORDS) == ids


@pytest.mark.parametrize(
    ("value", "decimals", "shown"),
    [
        ("14731.06854569", 1, "14731.1"),
        ("14731.05", 1, "14731.1"),
        ("-0.25", 1, "-0.3"),
        ("4.3", 1, "4.3"),
        ("3.6", 2, "3.60"),
        ("612345.4", 0, "612345"),
        ("3.60", None, "3.60"),
    ],
)
def test_display_value_rounds_to_published_precision(
    value: str, decimals: int | None, shown: str
) -> None:
    assert display_value(Decimal(value), decimals) == shown
