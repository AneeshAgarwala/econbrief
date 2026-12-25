"""Catalogue endpoints (DISC-1 to DISC-3), against a test database.

Observation values here are synthetic test inputs, not published figures.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.services.catalogue import display_value, update_due
from app.services.catalogue_data import (
    INDICATORS,
    KEY_INDICATORS,
    SEARCH_KEYWORDS,
    published_decimals,
)
from app.services.ingest import abs as abs_source
from app.services.ingest import rba as rba_source
from app.services.periods import period_label
from tests.conftest import store_values

FIRST = datetime(2026, 12, 1, tzinfo=UTC)
SECOND = datetime(2026, 12, 18, tzinfo=UTC)


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        store_values(s, "unemployment-rate-sa", [(date(2026, 1, 1), "4.1")], FIRST)
        # A revision of January plus a new month, in a later release.
        store_values(
            s,
            "unemployment-rate-sa",
            [(date(2026, 1, 1), "4.0"), (date(2026, 2, 1), "4.3")],
            SECOND,
            published=date(2026, 12, 17),
        )
        store_values(s, "cash-rate-target-m", [(date(2026, 11, 1), "3.60")], SECOND)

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
        ("house prices", "cpi-housing"),
        ("monthly cpi", "cpi-headline"),
        ("salary", "wage-price-index"),
        ("abs", "unemployment-rate"),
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


def test_search_matches_the_start_of_words_only(client: TestClient) -> None:
    def found(q: str) -> list[str]:
        body = client.get("/indicators/search", params={"q": q}).json()
        return [r["id"] for r in body["results"]]

    assert "wage-price-index" not in found("age")  # not inside "wage" or "average"
    assert "wage-price-index" in found("wag")
    assert found("house prices")[0] == "cpi-housing"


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
        (date(2026, 7, 1), "QS", "August 2026"),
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


@pytest.mark.parametrize(
    ("series_id", "value", "stated", "expected"),
    [
        ("cpi-trimmed-mean-qq-q", "1", None, 1),  # the source file drops the zero of 1.0
        ("cpi-trimmed-mean-qq-q", "1.25", None, 2),  # never fewer digits than published
        ("unemployment-rate-sa", "4.83083193", 1, 1),
        ("cash-rate-target-m", "4.35", None, None),
    ],
)
def test_published_decimals(
    series_id: str, value: str, stated: int | None, expected: int | None
) -> None:
    assert published_decimals(series_id, Decimal(value), stated) == expected


def test_dropped_trailing_zero_is_shown(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        rows = [(date(2026, 4, 1), "0.8"), (date(2026, 7, 1), "1")]
        store_values(s, "cpi-trimmed-mean-qq-q", rows, SECOND, decimals=None)
    body = client.get("/series/cpi-trimmed-mean-qq-q/observations").json()

    assert [r["display_value"] for r in body["observations"]] == ["0.8", "1.0"]
    assert body["observations"][1]["value"] == "1"  # stored exactly as published


def test_newer_monthly_figure_is_shown_beside_the_quarterly_one(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        store_values(s, "cpi-headline-yy-q", [(date(2026, 7, 1), "3.0")], SECOND)
        # September ends with the quarter, so it is not newer. October is.
        store_values(s, "cpi-headline-yy-m", [(date(2026, 9, 1), "3.1")], FIRST)
    assert client.get("/indicators/cpi-headline").json()["also_latest"] == []

    with seeded_factory.begin() as s:
        store_values(s, "cpi-headline-yy-m", [(date(2026, 10, 1), "3.2")], SECOND)
    [newer] = client.get("/indicators/cpi-headline").json()["also_latest"]
    assert (newer["display_value"], newer["period_label"]) == ("3.2", "October 2026")
    assert newer["calculated"] is False


def test_annual_growth_is_shown_when_only_a_level_is_published(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        store_values(s, "gdp-real-qq-sa", [(date(2026, 7, 1), "0.3")], SECOND)
        levels = [(date(2025, 7, 1), "1000"), (date(2026, 7, 1), "1021")]
        store_values(s, "gdp-real-level-sa", levels, SECOND)
        # No value a year earlier, so there is nothing to calculate.
        store_values(s, "gdp-nominal-sa", [(date(2026, 7, 1), "1000")], SECOND)
    by_id = {i["id"]: i for i in client.get("/themes/growth").json()["indicators"]}

    [growth] = by_id["gdp-real"]["also_latest"]
    assert (growth["display_value"], growth["unit"], growth["calculated"]) == ("2.1", "%", True)
    assert growth["measure"] == "% change on a year earlier"
    assert by_id["gdp-nominal"]["also_latest"] == []


def test_key_indicators_cover_every_theme(client: TestClient) -> None:
    body = client.get("/indicators/key").json()

    assert [i["id"] for i in body] == list(KEY_INDICATORS)
    assert len({i["theme_id"] for i in body}) == 4


def test_citation_and_check_date(client: TestClient) -> None:
    series = client.get("/indicators/unemployment-rate").json()["series"]

    assert series[0]["citation"] == (
        "Australian Bureau of Statistics, Unemployment rate: Rate, %, seasonally adjusted, "
        "monthly. LF, series M13.3.1599.20.AUS.M. Retrieved 18 Dec 2026 via EconBrief. "
        + abs_source.series_url("LF", "M13.3.1599.20.AUS.M")
    )
    assert "Retrieved" not in series[1]["citation"]
    assert series[1]["last_checked_at"] is None


def test_update_due() -> None:
    latest = date(2026, 10, 1)  # November ends on 30 November
    limit = date(2026, 12, 1) + timedelta(days=45)
    assert not update_due(latest, "M", limit)
    assert update_due(latest, "M", limit + timedelta(days=1))
    assert not update_due(latest, "Q", date(2027, 6, 15))
    assert update_due(latest, "Q", date(2027, 6, 16))
    assert not update_due(None, "M", limit)


def test_data_responses_can_be_cached_briefly(client: TestClient) -> None:
    assert client.get("/themes").headers["cache-control"] == "private, max-age=60"
    assert "cache-control" not in client.get("/health").headers
    assert "cache-control" not in client.get("/themes/nope").headers
