"""Comparisons of chosen series and the Excel export (Spec.md COMP-5, COMP-6).

Observation values here are synthetic test inputs, not published figures.
"""

import io
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.services.catalogue_data import all_series
from app.services.charts import LINE_COLOURS, LINE_DASHES
from app.services.comparisons_data import short_label
from app.services.series_types import SeriesType, series_type
from tests.conftest import store_values

AT = datetime(2026, 12, 18, tzinfo=UTC)
GDP = "gdp-real-level-sa"
NOMINAL = "gdp-nominal-sa"
CONSUMPTION = "household-consumption-sa"
EMPLOYMENT = "employment-sa"
TRIMMED_Q = "cpi-trimmed-mean-yy-q"
MEDIAN_M = "cpi-weighted-median-yy-m"


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    quarters = [date(2024 + i // 4, i % 4 * 3 + 1, 1) for i in range(8)]
    months = [date(2025, m, 1) for m in range(1, 13)]
    with seeded_factory.begin() as s:
        store_values(s, GDP, [(q, str(1000 + i)) for i, q in enumerate(quarters)], AT, decimals=0)
        # Nominal GDP starts a quarter later and has no September quarter 2024.
        nominal = [(q, str(2000 + i)) for i, q in enumerate(quarters) if i not in (0, 2)]
        store_values(s, NOMINAL, nominal, AT, decimals=0)
        store_values(s, CONSUMPTION, nominal, AT, decimals=0)
        store_values(s, EMPLOYMENT, [(m, "14000.123") for m in months], AT)
        store_values(s, TRIMMED_Q, [(q, "2.7512345678901") for q in quarters], AT)
        store_values(s, MEDIAN_M, [(m, "3.0") for m in months], AT)

    def override() -> Iterator[Session]:
        with seeded_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)


def _book(client: TestClient, **params: Any) -> Workbook:
    response = client.get("/compare/export.xlsx", params=params)
    assert response.status_code == 200
    return load_workbook(io.BytesIO(response.content))


# Types and labels


def test_every_series_has_a_type() -> None:
    counts = Counter(series_type(s.unit, s.measure) for _, s in all_series())
    assert counts == {
        SeriesType.ANNUAL_CHANGE: 8,
        SeriesType.QUARTERLY_CHANGE: 6,
        SeriesType.RATE: 10,
        SeriesType.INTEREST_RATE: 6,
        SeriesType.INDEX: 5,
        SeriesType.LEVEL: 11,
    }


def test_unknown_type_is_an_error() -> None:
    with pytest.raises(ValueError, match="No series type"):
        series_type("%", "Something new")


def test_index_series_share_a_base_period() -> None:
    """The published view of indexes relies on this: different bases must not share an axis."""
    assert len({s.measure for _, s in all_series() if s.unit == "index"}) == 1


def test_labels_tell_comparable_series_apart_and_fit_a_sheet_name() -> None:
    keys = []
    for _, s in all_series():
        text = short_label(s.id, s.name)
        assert len(text) <= 31 and not set(text) & set("[]:*?/\\")
        assert text not in ("About", "Combined")
        keys.append((series_type(s.unit, s.measure), s.seasonal_adjustment, text.lower()))
    assert len(keys) == len(set(keys))


def test_every_line_has_its_own_style() -> None:
    assert len(set(LINE_COLOURS)) == len({tuple(d) for d in LINE_DASHES}) == 4


# API


def test_series_list(client: TestClient) -> None:
    body = client.get("/series").json()
    assert len(body) == len(all_series())
    [rate] = [s for s in body if s["id"] == "housing-rate-standard-m"]
    assert rate["type"] == "interest_rate" and rate["type_label"] == "Interest rates"
    assert rate["label"] == "Standard variable rate"
    assert rate["theme_id"] == "rates" and rate["frequency"] == "M"


@pytest.mark.parametrize(
    ("series", "status", "message"),
    [
        ([GDP], 422, "Choose at least 2 series"),
        ([GDP, GDP], 422, "only once"),
        ([GDP, "nope"], 404, "No series with ID 'nope'"),
        (["cpi-trimmed-mean-yy-q", "cpi-trimmed-mean-qq-q"], 422, "different types"),
        ([EMPLOYMENT, "employment-trend"], 422, "mix seasonal adjustments"),
    ],
)
@pytest.mark.parametrize("path", ["/compare", "/compare/observations", "/compare/export.xlsx"])
def test_incompatible_selections(
    client: TestClient, path: str, series: list[str], status: int, message: str
) -> None:
    response = client.get(path, params={"series": series})
    assert response.status_code == status
    assert message in response.json()["detail"]


def test_views_depend_on_type_and_unit(client: TestClient) -> None:
    def views(*series: str) -> list[str]:
        body = client.get("/compare", params={"series": series}).json()
        assert all(v["axes"] == "shared" for v in body["views"])
        return [v["id"] for v in body["views"]]

    assert views(GDP, CONSUMPTION) == ["published", "annual-change"]
    assert views(GDP, NOMINAL) == ["annual-change"]  # constant and current prices
    assert views(GDP, EMPLOYMENT) == ["annual-change"]  # different units
    assert views("cpi-headline-index-q", "cpi-food-index-q") == ["published", "annual-change"]
    assert views(TRIMMED_Q, MEDIAN_M) == ["published"]


def test_different_price_bases_are_explained(client: TestClient) -> None:
    body = client.get("/compare", params={"series": [GDP, NOMINAL]}).json()
    assert body["context_note"].startswith("These series are valued at different prices")
    assert "do not show that one causes" in body["context_note"]

    about = _book(client, series=[GDP, NOMINAL])["About"]
    assert any("Their levels cannot be compared" in str(r[1]) for r in about.values)


def test_name_and_note(client: TestClient) -> None:
    body = client.get("/compare", params={"series": [GDP, NOMINAL]}).json()
    assert body["name"] == "Real GDP vs Nominal GDP"
    assert "do not show that one causes" in body["context_note"]

    rates = ["cash-rate-target-m", "bank-bill-90d-m", "govt-bond-3y-m", "govt-bond-10y-m"]
    data = client.get("/compare/observations", params={"series": rates}).json()
    assert data["name"] == "Interest rates: 4 series compared"

    levels = {"series": [GDP, CONSUMPTION, "business-investment-sa"]}
    data = client.get("/compare/observations", params=levels).json()
    assert data["name"] == "Levels: 3 series compared"
    data = client.get("/compare/observations", params={**levels, "view": "annual-change"}).json()
    assert data["name"] == "Annual % change: 3 series compared"


def test_labels_start_at_the_latest_date_of_any_series(client: TestClient) -> None:
    body = client.get("/compare/observations", params={"series": [TRIMMED_Q, MEDIAN_M]}).json()
    labels = [la for la in body["charts"][0]["layer"] if "dx" in la["mark"]]
    # The quarterly series ends in October, the monthly one in December.
    assert [la["data"]["values"][0]["date"] for la in labels] == ["2025-12-01"] * 2


def test_mixed_frequencies_are_not_resampled(client: TestClient) -> None:
    body = client.get(
        "/compare/observations", params={"series": [TRIMMED_Q, MEDIAN_M], "start": "2025-01-01"}
    ).json()
    assert "own frequency" in body["view"]["frequency_note"]
    assert [len(m["observations"]) for m in body["members"]] == [4, 12]


def test_unknown_view_and_bad_range(client: TestClient) -> None:
    params = {"series": [GDP, EMPLOYMENT]}
    unknown = client.get("/compare/observations", params={**params, "view": "published"})
    assert unknown.status_code == 404
    bad = {**params, "start": "2026-01-01", "end": "2025-01-01"}
    assert client.get("/compare/observations", params=bad).status_code == 422


def test_one_table_for_each_frequency(client: TestClient) -> None:
    def tables(*series: str) -> Any:
        params = {"series": series, "start": "2024-01-01"}
        return client.get("/compare/observations", params=params).json()["tables"]

    [table] = tables(GDP, CONSUMPTION)
    assert [c["label"] for c in table["columns"]] == ["Real GDP", "Household consumption"]
    assert table["total_periods"] == len(table["rows"]) == 8
    assert table["rows"][0]["period_label"] == "December quarter 2025"  # newest first
    assert table["rows"][0]["values"] == ["1,007", "2,007"]
    assert table["rows"][-1]["values"] == ["1,000", None]  # not published for that quarter

    quarterly, monthly = tables(TRIMMED_Q, MEDIAN_M)
    assert (quarterly["frequency"], monthly["frequency"]) == ("Q", "M")
    assert len(quarterly["rows"]) == 8 and len(monthly["rows"]) == 12


def test_a_survey_month_shares_the_row_of_its_quarter(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        quarters = [date(2024, 7, 1), date(2025, 7, 1)]
        store_values(s, "job-vacancies-sa", [(q, "300") for q in quarters], AT)
    params = {"series": ["job-vacancies-sa", GDP], "start": "2025-07-01"}
    [table] = client.get("/compare/observations", params=params).json()["tables"]
    assert [r["period_label"] for r in table["rows"]][-1] == "September quarter 2025"
    assert table["columns"][0]["subtitle"].endswith("middle month of each quarter")
    combined = list(_book(client, **params)["Combined"].values)
    assert combined[1][0] == "September quarter 2025"


def test_more_than_four_series_are_split_into_charts_with_the_same_axes(
    client: TestClient,
) -> None:
    levels = [GDP, NOMINAL, CONSUMPTION, EMPLOYMENT, "business-investment-sa"]
    params = {"series": levels, "view": "annual-change"}
    body = client.get("/compare/observations", params=params).json()
    first, second = body["charts"]
    assert first["title"]["text"].endswith("(chart 1 of 2)")
    assert len(first["title"]["subtitle"]) == 4 and len(second["title"]["subtitle"]) == 1
    domains = [
        la["encoding"]["y"]["scale"]["domain"]
        for chart in (first, second)
        for la in chart["layer"]
        if "scale" in la.get("encoding", {}).get("y", {})
    ]
    assert len(domains) == 10 and all(d == domains[0] for d in domains)
    png = client.get("/compare/chart.png", params={**params, "part": 2})
    assert png.content.startswith(b"\x89PNG")
    assert "comparison_2.png" in png.headers["content-disposition"]
    assert client.get("/compare/chart.png", params={**params, "part": 3}).status_code == 404


# Excel


def test_workbook_with_one_frequency_has_a_combined_sheet(client: TestClient) -> None:
    book = _book(client, series=[GDP, CONSUMPTION])

    names = ["About", "Combined", "Real GDP", "Household consumption"]
    assert book.sheetnames == names
    rows = list(book["Combined"].values)
    assert rows[0][2:] == ("Real GDP ($ million)", "Household consumption ($ million)")
    assert rows[1] == ("March quarter 2024", datetime(2024, 1, 1), 1000, None)
    assert rows[3] == ("September quarter 2024", datetime(2024, 7, 1), 1002, None)  # gap kept
    assert rows[4][2:] == (1003, 2003)
    assert len(rows) == 1 + 8

    changes = _book(client, series=[GDP, CONSUMPTION], view="annual-change")["Combined"]
    assert changes["C1"].value == "Real GDP (% change on a year earlier)"
    assert len(list(book["Household consumption"].values)) == 5 + 6  # no row invented for the gap


def test_workbook_with_two_frequencies_has_no_combined_sheet(client: TestClient) -> None:
    book = _book(client, series=[TRIMMED_Q, MEDIAN_M])

    assert book.sheetnames == ["About", "Trimmed mean", "Monthly weighted median"]
    sheet = book["Trimmed mean"]
    assert [c.value for c in sheet[5]][:4] == [
        "Period",
        "Period start",
        "Value (%)",
        "Unrounded value",
    ]
    assert sheet["C6"].value == 2.8 and sheet["C6"].number_format == "0.0"
    assert sheet["D6"].value == 2.7512345678901
    assert sheet["E6"].value


def test_workbook_values_match_the_api(client: TestClient) -> None:
    params = {"series": [GDP, EMPLOYMENT], "start": "2025-04-01"}
    rows = client.get("/compare/observations", params=params).json()["members"][0]["observations"]
    sheet = _book(client, **params)["Real GDP"]

    cells = [r for r in sheet.iter_rows(min_row=6, values_only=True)]
    assert [(r[0], str(r[2]), r[3], r[4], r[5]) for r in cells] == [
        (
            o["period_label"],
            o["display_value"],
            float(o["value"]),
            o["release_tag"],
            o["compared_release_tag"],
        )
        for o in rows
    ]


def test_about_sheet_carries_provenance(client: TestClient) -> None:
    about = _book(client, series=[GDP, EMPLOYMENT])["About"]
    text = {row[0]: row[1:3] for row in about.values if row[0]}

    assert text["Series ID"] == ("M1.GPM.20.AUS.Q", "M3.3.1599.20.AUS.M")
    assert text["Latest retrieval (UTC)"][0] == "2026-12-18T00:00:00+00:00"
    assert text["Licence"] == ("CC BY 4.0", "CC BY 4.0")
    assert text["Transformation"] == ("% change on a year earlier",) * 2
    notes = [row[1] for row in about.values if row[0] == "Note"]
    assert any("Calculated by EconBrief" in str(n) for n in notes)
    assert any("Nothing is resampled" in str(n) for n in notes)
    assert any("do not show that one causes" in str(n) for n in notes)


def test_workbook_without_data_and_filename(client: TestClient) -> None:
    params = {"series": ["unemployment-rate-sa", "participation-rate-sa"], "start": "2025-01-01"}
    response = client.get("/compare/export.xlsx", params=params)
    assert response.headers["content-disposition"] == (
        'attachment; filename="econbrief_comparison_published_2025-01-01.xlsx"'
    )
    about = _book(client, **params)["About"]
    assert ("Periods", "No observations", "No observations") in [r[:3] for r in about.values]
