"""Series observations, chart, CSV and transformations (EXPL-1 to EXPL-5), against a test
database.

Observation values here are synthetic test inputs, not published figures.
"""

import csv
import io
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.services.charts import SOURCE_LAYER, VEGA_LITE_SCHEMA, with_unit
from tests.conftest import store_values

FIRST = datetime(2026, 12, 1, tzinfo=UTC)
SECOND = datetime(2026, 12, 18, tzinfo=UTC)
SERIES = "unemployment-rate-sa"
INDEX = "cpi-headline-index-q"


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        store_values(
            s, SERIES, [(date(2026, 1, 1), "4.1"), (date(2026, 2, 1), "4.24")], FIRST, decimals=1
        )
        # Revises February and adds March in a later release.
        store_values(
            s,
            SERIES,
            [(date(2026, 2, 1), "4.26"), (date(2026, 3, 1), "4.31")],
            SECOND,
            published=date(2026, 12, 17),
            decimals=1,
        )
        # A % change series that crosses zero.
        store_values(
            s,
            "gdp-real-qq-sa",
            [(date(2026, 1, 1), "-0.2"), (date(2026, 4, 1), "0.5")],
            SECOND,
            decimals=1,
        )
        # A quarterly index with no observation for the March quarter 2025.
        store_values(
            s,
            INDEX,
            [
                (date(2024, 7, 1), "99.0"),
                (date(2024, 10, 1), "100.0"),
                (date(2025, 4, 1), "101.0"),
                (date(2025, 7, 1), "102.0"),
                (date(2025, 10, 1), "104.0"),
            ],
            FIRST,
        )
        store_values(s, INDEX, [(date(2026, 1, 1), "103.0")], SECOND)

    def override() -> Iterator[Session]:
        with seeded_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)


def _layers(chart: dict[str, Any]) -> list[dict[str, Any]]:
    layers: list[dict[str, Any]] = chart["layer"]
    return layers


def test_observations_use_each_period_current_value(client: TestClient) -> None:
    body = client.get(f"/series/{SERIES}/observations").json()

    rows = body["observations"]
    assert [r["period_start"] for r in rows] == ["2026-01-01", "2026-02-01", "2026-03-01"]
    assert [r["value"] for r in rows] == ["4.1", "4.26", "4.31"]
    assert [r["display_value"] for r in rows] == ["4.1", "4.3", "4.3"]
    assert rows[0]["release_tag"] == "retrieved-2026-12-01T0000Z"
    assert rows[1]["release_tag"] == "published-2026-12-17"
    assert rows[0]["period_label"] == "January 2026"
    assert body["indicator_name"] == "Unemployment rate"
    assert body["series"]["subtitle"] == "Rate, %, seasonally adjusted, monthly"
    assert body["start"] is None and body["end"] is None


def test_range_is_inclusive(client: TestClient) -> None:
    body = client.get(
        f"/series/{SERIES}/observations", params={"start": "2026-02-01", "end": "2026-03-01"}
    ).json()

    assert [r["period_start"] for r in body["observations"]] == ["2026-02-01", "2026-03-01"]
    assert body["start"] == "2026-02-01"
    assert len(body["chart"]["data"]["values"]) == 2


def test_start_after_end_is_rejected(client: TestClient) -> None:
    response = client.get(
        f"/series/{SERIES}/observations", params={"start": "2026-03-01", "end": "2026-01-01"}
    )

    assert response.status_code == 422
    assert "start date" in response.json()["detail"]
    csv_response = client.get(
        f"/series/{SERIES}/observations.csv", params={"start": "2026-03-01", "end": "2026-01-01"}
    )
    assert csv_response.status_code == 422


def test_unknown_series_is_404(client: TestClient) -> None:
    assert client.get("/series/nope/observations").status_code == 404
    assert client.get("/series/nope/observations.csv").status_code == 404


def test_chart_follows_brand_conventions(client: TestClient) -> None:
    body = client.get(f"/series/{SERIES}/observations").json()
    chart = body["chart"]

    assert chart["$schema"] == VEGA_LITE_SCHEMA
    assert chart["title"]["text"] == "Unemployment rate: 4.3% in March 2026"
    assert chart["title"]["subtitle"] == "Rate, %, seasonally adjusted, monthly"
    assert chart["data"]["values"][-1] == {
        "date": "2026-03-01",
        "value": 4.31,
        "display": "4.3",
        "period": "March 2026",
    }
    layers = _layers(chart)
    line, points, source = layers
    assert line["mark"]["type"] == "line"
    assert line["encoding"]["y"]["title"] == "%"
    assert points["encoding"]["tooltip"][1]["field"] == "display"
    assert source["name"] == SOURCE_LAYER
    assert source["mark"]["text"] == body["series"]["source_line"]
    assert source["mark"]["text"].startswith("Source: ABS, Unemployment rate (series ")
    assert source["mark"]["text"].endswith(", retrieved 18 Dec 2026.")
    assert chart["description"] == (
        "Line chart of Unemployment rate (Rate, %, seasonally adjusted, monthly), from "
        "January 2026 to March 2026. The latest value is 4.3% in March 2026."
    )


def test_chart_adds_zero_line_when_values_cross_zero(client: TestClient) -> None:
    chart = client.get("/series/gdp-real-qq-sa/observations").json()["chart"]

    assert _layers(chart)[0]["mark"]["type"] == "rule"
    assert len(_layers(chart)) == 4


def test_empty_range_still_has_a_chart_description(client: TestClient) -> None:
    body = client.get(f"/series/{SERIES}/observations", params={"start": "2027-01-01"}).json()

    assert body["observations"] == []
    assert "no observations to show" in body["chart"]["description"]


def _csv(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def test_csv_has_metadata_header_then_rows(client: TestClient) -> None:
    response = client.get(f"/series/{SERIES}/observations.csv", params={"start": "2026-02-01"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert (
        response.headers["content-disposition"]
        == 'attachment; filename="econbrief_unemployment-rate-sa_2026-02-01.csv"'
    )
    rows = _csv(response.text)
    meta = {r[0]: r[1] for r in rows if len(r) == 2}
    assert meta["Indicator"] == "Unemployment rate"
    assert meta["Unit"] == "%"
    assert meta["Seasonal adjustment"] == "Seasonally adjusted"
    assert meta["Source"] == "Australian Bureau of Statistics"
    assert meta["EconBrief series ID"] == SERIES
    assert meta["Latest retrieval (UTC)"] == "2026-12-18T00:00:00+00:00"
    assert meta["Latest release"] == "published-2026-12-17"
    assert meta["Periods"] == "February 2026 to March 2026"
    assert meta["Licence"] == "CC BY 4.0"
    start = rows.index(["Period", "Period start", "Value", "Unrounded value", "Release"])
    assert rows[start - 1] == []
    assert rows[start + 1 :] == [
        ["February 2026", "2026-02-01", "4.3", "4.26", "published-2026-12-17"],
        ["March 2026", "2026-03-01", "4.3", "4.31", "published-2026-12-17"],
    ]


def test_csv_for_series_without_data(client: TestClient) -> None:
    response = client.get("/series/employment-sa/observations.csv")
    meta = {r[0]: r[1] for r in _csv(response.text) if len(r) == 2}

    assert meta["Periods"] == "No observations"
    assert meta["Latest retrieval (UTC)"] == "Not yet retrieved"
    assert response.headers["content-disposition"].endswith('econbrief_employment-sa.csv"')


def test_series_lists_its_transformations(client: TestClient) -> None:
    body = client.get("/indicators/cpi-headline").json()
    by_id = {s["id"]: s["transformations"] for s in body["series"]}

    assert by_id[INDEX] == [
        {"id": "level", "label": "Level"},
        {"id": "pct_change_previous", "label": "% change on previous quarter"},
        {"id": "pct_change_year", "label": "% change on a year earlier"},
    ]
    assert by_id["cpi-headline-yy-q"] == [{"id": "level", "label": "Level"}]


def test_level_is_the_default(client: TestClient) -> None:
    body = client.get(f"/series/{INDEX}/observations").json()

    assert body["transformation"] == {"id": "level", "label": "Level"}
    assert body["unit"] == "index"
    assert body["note"] is None
    assert body["subtitle"] == body["series"]["subtitle"]


def test_previous_period_change_leaves_gaps_unfilled(client: TestClient) -> None:
    body = client.get(
        f"/series/{INDEX}/observations", params={"transform": "pct_change_previous"}
    ).json()

    rows = body["observations"]
    # September 2024 has nothing before it; June 2025 has no March quarter to compare with.
    assert [(r["period_label"], r["value"], r["display_value"]) for r in rows] == [
        ("December quarter 2024", "1.010101", "1.0"),
        ("June quarter 2025", None, ""),
        ("September quarter 2025", "0.990099", "1.0"),
        ("December quarter 2025", "1.960784", "2.0"),
        ("March quarter 2026", "-0.961538", "-1.0"),
    ]
    assert rows[-1]["release_tag"] == "retrieved-2026-12-18T0000Z"
    assert rows[-1]["compared_release_tag"] == "retrieved-2026-12-01T0000Z"
    assert body["unit"] == "%"
    assert body["subtitle"] == "% change on previous quarter, %, original, quarterly"
    assert "Calculated by EconBrief" in body["note"]

    chart = body["chart"]
    assert chart["title"]["subtitle"] == body["subtitle"]
    assert chart["data"]["values"][1]["value"] is None
    line = next(layer for layer in _layers(chart) if layer["mark"]["type"] == "line")
    assert line["encoding"]["y"]["title"] == "%"
    assert line["mark"]["invalid"] == "break-paths-show-domains"
    source_lines = _layers(chart)[-1]["mark"]["text"]
    assert any(t.endswith("% change calculated by EconBrief.") for t in source_lines)
    assert _layers(chart)[0]["mark"]["type"] == "rule"  # changes cross zero
    # March 2025 has no row in the source, and June 2025 has nothing to compare with.
    assert "2 periods have no value and are left as a gap." in chart["description"]
    # The start of the monthly CPI is a recorded break within the range.
    assert source_lines[-1] == "1. December quarter 2025: Monthly CPI starts."
    assert chart["description"].endswith(
        "Marked breaks: 1. December quarter 2025: Monthly CPI starts."
    )


def test_year_earlier_change_uses_history_before_the_range(client: TestClient) -> None:
    body = client.get(
        f"/series/{INDEX}/observations",
        params={"transform": "pct_change_year", "start": "2025-10-01"},
    ).json()

    assert [(r["period_label"], r["display_value"]) for r in body["observations"]] == [
        ("December quarter 2025", "4.0"),
        ("March quarter 2026", ""),  # no March quarter 2025 to compare with
    ]


@pytest.mark.parametrize(
    ("value", "unit", "shown"),
    [
        ("4.8", "%", "4.8%"),
        ("4.35", "% p.a.", "4.35% p.a."),
        ("720867", "$ million", "$720,867 million"),
        ("-12", "$", "-$12"),
        ("103.60", "index", "103.60"),
        ("14731.1", "persons ('000)", "14,731.1 thousand persons"),
    ],
)
def test_with_unit(value: str, unit: str, shown: str) -> None:
    assert with_unit(value, unit) == shown


def test_change_is_refused_for_series_in_per_cent(client: TestClient) -> None:
    response = client.get(f"/series/{SERIES}/observations", params={"transform": "pct_change_year"})

    assert response.status_code == 422
    assert "already in per cent" in response.json()["detail"]
    assert client.get(f"/series/{INDEX}/observations", params={"transform": "x"}).status_code == 422


def test_csv_labels_the_transformation(client: TestClient) -> None:
    response = client.get(
        f"/series/{INDEX}/observations.csv", params={"transform": "pct_change_previous"}
    )

    assert response.headers["content-disposition"].endswith(
        f'econbrief_{INDEX}_pct_change_previous.csv"'
    )
    rows = _csv(response.text)
    meta = {r[0]: r[1] for r in rows if len(r) == 2}
    assert meta["Transformation"] == "% change on previous quarter"
    assert meta["Unit"] == "%"
    assert meta["Measure"] == "Index (Sep 2025 = 100)"
    assert "Calculated by EconBrief" in meta["Values"]
    header = ["Period", "Period start", "Value", "Unrounded value", "Release", "Comparison release"]
    start = rows.index(header)
    assert rows[start + 2] == ["June quarter 2025", "2025-04-01", "", "", FIRST_TAG, ""]
    assert rows[-1] == [
        "March quarter 2026",
        "2026-01-01",
        "-1.0",
        "-0.961538",
        SECOND_TAG,
        FIRST_TAG,
    ]


FIRST_TAG = "retrieved-2026-12-01T0000Z"
SECOND_TAG = "retrieved-2026-12-18T0000Z"
