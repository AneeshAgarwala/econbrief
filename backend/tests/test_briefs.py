"""Briefs. Observation values are synthetic, not published figures."""

import io
import zipfile
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.schemas.catalogue import ObservationRow
from app.services import chart_export
from app.services.brief_text import describe_change
from tests.conftest import store_values
from tests.test_guidance import CAUSAL

SA = "unemployment-rate-sa"
GDP = "gdp-real-level-sa"
FIRST = datetime(2026, 12, 17, tzinfo=UTC)
LATER = datetime(2027, 1, 14, tzinfo=UTC)


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        rates = [(date(2025 + m // 12, m % 12 + 1, 1), f"{4 + m / 10:.1f}") for m in range(14)]
        store_values(s, SA, rates, FIRST)
        levels = [(date(2025, 7, 1), "1000"), (date(2026, 4, 1), "1010"), (date(2026, 7, 1), "990")]
        store_values(s, GDP, levels, FIRST, decimals=0)

    def session() -> Iterator[Session]:
        with seeded_factory() as s:
            yield s

    app = create_app()
    app.dependency_overrides[get_session] = session
    yield TestClient(app)


def create(client: TestClient, **request: object) -> dict[str, Any]:
    response = client.post("/briefs", json={"series_id": SA, **request})
    assert response.status_code == 201, response.text
    body: dict[str, Any] = response.json()
    return body


def texts(brief: dict[str, Any]) -> dict[str, str]:
    return {s["id"]: s["text"] for s in brief["sections"]}


def row(value: str, display: str | None = None) -> ObservationRow:
    return ObservationRow(
        period_start=date(2026, 1, 1),
        period_label="January 2026",
        value=value,
        display_value=display or value,
        release_tag="t",
    )


@pytest.mark.parametrize(
    ("now", "before", "unit", "expected"),
    [
        (row("4.8308", "4.8"), row("4.4611", "4.5"), "%", "0.3 percentage points higher than"),
        (row("4.35"), row("4.60"), "% p.a.", "0.25 percentage points lower than"),
        (row("4.81", "4.8"), row("4.79", "4.8"), "%", "the same as"),
        (row("990"), row("1010"), "$ million", "2.0% lower than"),  # 990/1010 - 1 = -1.98%
        (row("104.94"), row("99.66"), "index", "5.3% higher than"),  # +5.298%
        (row("100.01"), row("100.00"), "index", "within 0.1% of"),
        (row("100"), row("100"), "index", "the same as"),
        (row("5"), row("-5"), "$ million", "higher than"),
        (row("-6"), row("-5"), "$ million", "lower than"),
        (row("0"), row("0"), "$ million", "the same as"),
    ],
)
def test_describe_change(
    now: ObservationRow, before: ObservationRow, unit: str, expected: str
) -> None:
    assert describe_change(now, before, unit) == expected


def test_create_fills_in_the_template_from_the_view(client: TestClient) -> None:
    brief = create(client, start="2025-06-01")

    assert [s["id"] for s in brief["sections"]] == [
        "overview",
        "latest",
        "trend",
        "context",
        "shows",
        "suggests",
        "limitations",
        "sources",
    ]
    assert brief["title"] == "Unemployment rate: February 2026"
    filled = texts(brief)
    # The year-earlier value is before the start of the range, but is still compared.
    assert filled["latest"] == (
        "The latest value shown is 5.3% in February 2026. "
        "This is 0.1 percentage points higher than the previous month (5.2% in January 2026). "
        "This is 1.2 percentage points higher than a year earlier (4.1% in February 2025)."
    )
    assert "covers June 2025 to February 2026, monthly" in filled["trend"]
    assert "lowest value was 4.5% (June 2025)" in filled["trend"]
    assert "highest was 5.3% (February 2026)" in filled["trend"]
    assert "series M13.3.1599.20.AUS.M. Retrieved 17 Dec 2026" in filled["sources"]
    assert "CC BY" in filled["sources"]
    # The user writes these. Nothing is put in them, least of all an interpretation.
    assert [filled[k] for k in ("shows", "suggests", "limitations")] == ["", "", ""]
    [table] = brief["tables"]
    assert table["total_periods"] == 9
    assert [r["period_label"] for r in table["rows"]][:2] == ["February 2026", "January 2026"]
    assert not any(CAUSAL.search(t) for t in filled.values())
    assert not brief["data_changed"]


def test_level_and_change_views(client: TestClient) -> None:
    level = texts(create(client, series_id=GDP))
    assert "is $990 million in the September quarter 2026" in level["latest"]
    assert "2.0% lower than the previous quarter ($1,010 million" in level["latest"]

    change = create(client, series_id=GDP, transform="pct_change_year")
    filled = texts(change)
    assert "is -1.0% in the September quarter 2026" in filled["latest"]
    assert "There is no value for a year earlier" in filled["latest"]
    assert "Calculated by EconBrief" in filled["overview"]


def test_equal_highs_and_lows_are_counted_as_displayed(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        # The first two both show 3.4%, although one is lower in the unrounded data.
        values = [(date(2026, 1, 1), "3.41"), (date(2026, 2, 1), "3.44"), (date(2026, 3, 1), "4")]
        store_values(s, "unemployment-rate-trend", values, FIRST)
    trend = texts(create(client, series_id="unemployment-rate-trend"))["trend"]
    assert "lowest value was 3.4% (in 2 periods, most recently February 2026)" in trend
    assert "highest was 4.0% (March 2026)" in trend


def test_breaks_are_listed_only_in_the_range_shown(client: TestClient) -> None:
    assert "not recorded any breaks" in texts(create(client, start="2026-01-01"))["context"]


def test_views_that_cannot_make_a_brief(client: TestClient) -> None:
    def status(**request: object) -> int:
        response = client.post("/briefs", json={"series_id": SA, **request})
        return int(response.status_code)

    assert status(series_id="nope") == 404
    assert status(start="2030-01-01") == 422
    assert status(start="2026-02-01", end="2026-01-01") == 422
    assert status(transform="pct_change_year") == 422
    assert client.get("/briefs").json() == []


def test_edits_are_saved_flagged_and_can_be_undone(client: TestClient) -> None:
    brief = create(client)
    url = f"/briefs/{brief['id']}"
    changes = {"title": "  My brief ", "sections": {"suggests": "Mine.", "latest": "Changed."}}
    saved = client.patch(url, json=changes).json()

    assert saved == client.get(url).json()
    assert saved["title"] == "My brief"
    assert {s["id"]: s["edited"] for s in saved["sections"] if s["text"]}["latest"] is True
    assert texts(saved)["suggests"] == "Mine."
    # A section the user writes is never "edited": there is no generated text to compare.
    assert [s["id"] for s in saved["sections"] if s["edited"]] == ["latest"]

    original = texts(brief)["latest"]
    restored = client.patch(url, json={"sections": {"latest": original}}).json()
    assert not any(s["edited"] for s in restored["sections"])
    assert texts(restored)["suggests"] == "Mine."  # sections left out are kept

    assert client.patch(url, json={"title": "  "}).status_code == 422
    assert client.patch(url, json={"sections": {"other": "x"}}).status_code == 422


def test_list_and_delete(client: TestClient) -> None:
    a, b = create(client), create(client, series_id=GDP)
    client.patch(f"/briefs/{a['id']}", json={"title": "Newest"})
    listed = client.get("/briefs")
    assert [x["title"] for x in listed.json()] == ["Newest", b["title"]]
    assert listed.headers["cache-control"] == "no-store"

    url = f"/briefs/{a['id']}"
    assert client.delete(url).status_code == 204
    for response in (
        client.get(url),
        client.patch(url, json={}),
        client.delete(url),
        client.get(f"{url}/export.zip"),
    ):
        assert response.status_code == 404


def test_a_revision_does_not_change_a_saved_brief(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    brief = create(client)
    fixed = create(client, end="2026-01-01")
    with seeded_factory.begin() as s:
        store_values(s, SA, [(date(2026, 2, 1), "9.9")], LATER)

    now = client.get(f"/briefs/{brief['id']}").json()
    assert now["data_changed"] is True
    assert {**now, "data_changed": False} == brief
    # The revised period is outside this one's range.
    assert client.get(f"/briefs/{fixed['id']}").json()["data_changed"] is False


def test_export_holds_the_brief_its_chart_and_data(client: TestClient) -> None:
    brief = create(client)
    changes = {"title": "Jobs: a [test]", "sections": {"suggests": "My view.", "trend": "Edited."}}
    client.patch(f"/briefs/{brief['id']}", json=changes)
    response = client.get(f"/briefs/{brief['id']}/export.zip")

    assert 'filename="econbrief_jobs-a-test.zip"' in response.headers["content-disposition"]
    files = zipfile.ZipFile(io.BytesIO(response.content))
    assert set(files.namelist()) == {"brief.md", "chart.png", "chart.svg", "data.csv"}
    assert files.read("chart.png").startswith(b"\x89PNG")
    assert "Source: ABS, Unemployment rate" in files.read("chart.svg").decode()
    assert "February 2026,2026-02-01,5.3" in files.read("data.csv").decode()

    text = files.read("brief.md").decode()
    assert text.startswith("# Jobs: a [test]\n")
    for number, section in enumerate(brief["sections"], start=1):
        assert f"## {number}. {section['title']}" in text
    assert "Draft guidance" in text  # not reviewed yet, so the export says so
    assert "](chart.png)" in text
    assert "| Period | Unemployment rate (%) |" in text
    assert "| February 2026 | 5.3 |" in text
    assert "latest 12 of 14 periods" in text
    assert "My view." in text
    assert text.count("Edited by the author") == 1
    assert text.count("Not written yet") == 2


@pytest.mark.parametrize(
    "path",
    [
        f"/series/{SA}/chart",
        "/comparisons/unemployment-vs-wages/chart",
        f"/compare/chart.{{fmt}}?series={SA}&series=participation-rate-sa",
    ],
)
def test_any_chart_can_be_downloaded(client: TestClient, path: str) -> None:
    def url(fmt: str) -> str:
        return path.format(fmt=fmt) if "{fmt}" in path else f"{path}.{fmt}"

    png = client.get(url("png"))
    assert png.status_code == 200, png.text
    assert png.headers["content-type"] == "image/png"
    assert png.content.startswith(b"\x89PNG")
    svg = client.get(url("svg"))
    assert svg.headers["content-type"].startswith("image/svg+xml")
    assert b"Source: ABS" in svg.content
    assert client.get(url("gif")).status_code == 422


def test_rendering_cannot_fetch_remote_data() -> None:
    spec = {"data": {"url": "https://example.test/x.csv"}, "mark": "point", "encoding": {}}
    with pytest.raises(ValueError):
        chart_export.render_chart(spec, chart_export.ChartFormat.SVG)
