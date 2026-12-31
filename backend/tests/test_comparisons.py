"""Predefined comparisons (Spec.md COMP-1 to COMP-3), against a test database.

Observation values here are synthetic test inputs, not published figures.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.services.catalogue_data import all_series
from app.services.charts import LABEL_GAP_PX, PLOT_HEIGHT, _label_offsets
from app.services.comparisons import InvalidComparisonError, SeriesFacts, check_view
from app.services.comparisons_data import COMPARISONS, Axes, MemberDef, ViewDef
from app.services.transforms import Transformation
from tests.conftest import store_values

AT = datetime(2026, 12, 18, tzinfo=UTC)
CATALOGUE = {s.id: SeriesFacts(s.unit, s.seasonal_adjustment, s.measure) for _, s in all_series()}


def _months(first: date, count: int, step: int = 1) -> list[date]:
    out = []
    for i in range(count):
        index = first.year * 12 + first.month - 1 + i * step
        out.append(date(index // 12, index % 12 + 1, 1))
    return out


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        # Quarterly CPI annual % change from 2025, monthly cash rate from mid-2025.
        quarters = _months(date(2025, 1, 1), 6, step=3)
        store_values(s, "cpi-headline-yy-q", [(q, "3.0") for q in quarters], AT)
        months = _months(date(2025, 7, 1), 18)
        store_values(s, "cash-rate-target-m", [(m, "3.85") for m in months], AT, decimals=2)
        # Quarterly real GDP and monthly employment levels over two years.
        gdp = [(q, str(100000 + i * 1000)) for i, q in enumerate(_months(date(2024, 1, 1), 8, 3))]
        store_values(s, "gdp-real-level-sa", gdp, AT, decimals=0)
        emp = [(m, str(14000 + i * 10)) for i, m in enumerate(_months(date(2024, 1, 1), 24))]
        store_values(s, "employment-sa", emp, AT)

    def override() -> Iterator[Session]:
        with seeded_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)


# Definitions and rules


@pytest.mark.parametrize("view", [v for c in COMPARISONS for v in c.views], ids=lambda v: v.id)
def test_every_predefined_view_meets_the_rules(view: ViewDef) -> None:
    check_view(view, CATALOGUE)


def test_comparison_ids_are_unique() -> None:
    ids = [c.id for c in COMPARISONS]
    assert len(ids) == len(set(ids))


def _view(*members: MemberDef, axes: Axes = Axes.SHARED) -> ViewDef:
    return ViewDef("v", "View", members, axes)


@pytest.mark.parametrize(
    ("view", "message"),
    [
        (_view(MemberDef("employment-sa", "E")), "at least two"),
        (_view(MemberDef("employment-sa", "E"), MemberDef("nope", "N")), "unknown series"),
        (
            _view(MemberDef("employment-sa", "E"), MemberDef("employment-trend", "T")),
            "mix seasonal adjustments",
        ),
        (
            _view(
                MemberDef("unemployment-rate-sa", "U", Transformation.YEAR_EARLIER),
                MemberDef("employment-sa", "E"),
            ),
            "has no",
        ),
        (
            _view(MemberDef("employment-sa", "E"), MemberDef("gdp-real-level-sa", "G")),
            "cannot share an axis",
        ),
        (
            _view(
                MemberDef("employment-sa", "E", Transformation.YEAR_EARLIER),
                MemberDef("gdp-real-level-sa", "G", Transformation.YEAR_EARLIER),
                axes=Axes.DUAL,
            ),
            "two axes are only",
        ),
        (
            _view(MemberDef("gdp-real-level-sa", "R"), MemberDef("gdp-nominal-sa", "N")),
            "constant and current prices",
        ),
    ],
)
def test_rule_breaks_are_rejected(view: ViewDef, message: str) -> None:
    with pytest.raises(InvalidComparisonError, match=message):
        check_view(view, CATALOGUE)


def test_per_cent_units_share_an_axis() -> None:
    check_view(
        _view(MemberDef("cpi-headline-yy-q", "C"), MemberDef("cash-rate-target-m", "R")),
        CATALOGUE,
    )


def test_label_offsets_keep_close_labels_apart() -> None:
    ends = [4.0, 4.01, 9.0]
    offsets = _label_offsets(ends, 0.0, 10.0)

    assert offsets[2] == 0  # far from the others: not moved
    placed = [PLOT_HEIGHT * (10.0 - v) / 10.0 + o for v, o in zip(ends, offsets, strict=True)]
    assert abs(placed[0] - placed[1]) >= LABEL_GAP_PX - 1e-9


# API


def test_list_and_filter_by_indicator(client: TestClient) -> None:
    every = client.get("/comparisons").json()
    assert [c["id"] for c in every] == [c.id for c in COMPARISONS]

    cash = client.get("/comparisons", params={"indicator": "cash-rate-target"}).json()
    assert [c["id"] for c in cash] == ["cpi-vs-cash-rate", "cash-rate-vs-housing-rates"]
    assert cash[0]["labels"] == ["CPI, annual % change", "Cash rate target"]
    assert client.get("/comparisons", params={"indicator": "nope"}).json() == []


def test_detail_gives_shared_start_and_frequency_note(client: TestClient) -> None:
    body = client.get("/comparisons/cpi-vs-cash-rate").json()

    [view] = body["views"]
    assert view["axes"] == "shared"
    assert view["shared_start"] == "2025-07-01"  # the cash rate starts later
    assert view["latest"] == "2026-12-01"
    assert view["warning"] is None
    assert "own frequency" in view["frequency_note"]
    assert "Nothing is resampled" in view["frequency_note"]
    cpi, cash = view["members"]
    assert cpi["unit"] == "%" and cash["unit"] == "% p.a."
    assert cash["subtitle"] == "Monthly average, % p.a., original, monthly"
    assert cpi["indicator_id"] == "cpi-headline"


def test_each_series_keeps_its_own_frequency(client: TestClient) -> None:
    body = client.get(
        "/comparisons/cpi-vs-cash-rate/observations", params={"start": "2025-07-01"}
    ).json()

    cpi, cash = body["members"]
    assert [r["period_label"] for r in cpi["observations"]] == [
        "September quarter 2025",
        "December quarter 2025",
        "March quarter 2026",
        "June quarter 2026",
    ]
    assert len(cash["observations"]) == 18
    chart = body["charts"][0]
    assert {d["series"] for d in chart["data"]["values"]} == {
        "CPI, annual % change",
        "Cash rate target",
    }
    assert len(chart["data"]["values"]) == 4 + 18
    assert chart["title"]["subtitle"][1] == (
        "Cash rate target: Monthly average, % p.a., original, monthly"
    )


def test_shared_axis_chart_labels_lines_directly(client: TestClient) -> None:
    chart = client.get("/comparisons/cpi-vs-cash-rate/observations").json()["charts"][0]
    layers: list[dict[str, Any]] = chart["layer"]

    lines = [la for la in layers if la["mark"]["type"] == "line"]
    assert [la["mark"]["strokeDash"] for la in lines] == [[], [6, 3]]
    assert {la["encoding"]["y"]["title"] for la in lines} == {"%"}
    labels = [la for la in layers if la["mark"]["type"] == "text" and "dx" in la["mark"]]
    assert [la["mark"]["text"] for la in labels] == ["CPI, annual % change", "Cash rate target"]
    assert [i["label"] for i in chart["usermeta"]["legend"]] == [
        la["mark"]["text"] for la in labels
    ]
    assert "resolve" not in chart
    assert chart["description"].startswith(
        "Line chart comparing CPI, annual % change (Annual % change, %, original, quarterly) "
        "and Cash rate target"
    )


def test_default_view_converts_both_to_annual_change(client: TestClient) -> None:
    body = client.get("/comparisons/gdp-vs-employment/observations").json()

    assert body["view"]["id"] == "annual-change"
    gdp, emp = body["view"]["members"]
    assert gdp["transformation"]["id"] == emp["transformation"]["id"] == "pct_change_year"
    assert gdp["unit"] == emp["unit"] == "%"
    assert "Calculated by EconBrief" in gdp["note"]
    gdp_rows, emp_rows = body["members"]
    assert gdp_rows["observations"][0]["period_label"] == "March quarter 2025"
    assert emp_rows["observations"][0]["period_label"] == "January 2025"
    assert body["charts"][0]["layer"][-1]["mark"]["text"][-1] == (
        "% changes calculated by EconBrief from the published values."
    )


def test_dual_axis_view_carries_a_warning(client: TestClient) -> None:
    body = client.get(
        "/comparisons/gdp-vs-employment/observations", params={"view": "levels"}
    ).json()

    view = body["view"]
    assert view["axes"] == "dual"
    assert "each has its own axis" in view["warning"]
    chart = body["charts"][0]
    assert chart["resolve"] == {"scale": {"y": "independent"}}
    assert any(line.startswith("Warning: ") for line in chart["title"]["subtitle"])
    left, right = (la["layer"][0]["encoding"]["y"] for la in chart["layer"][:2])
    assert left["axis"]["orient"] == "left" and right["axis"]["orient"] == "right"
    assert left["title"] == "Real GDP ($ million)"
    assert chart["description"].endswith("in December 2025.")
    assert "on two separate axes" in chart["description"]


def test_three_series_alt_text_lists_them(client: TestClient) -> None:
    chart = client.get("/comparisons/cash-rate-vs-housing-rates/observations").json()["charts"][0]

    assert chart["description"].startswith("Line chart comparing Cash rate target (")
    assert ", Standard variable rate (" in chart["description"]
    assert " and Outstanding variable rate (" in chart["description"]


def test_comparison_without_data(client: TestClient) -> None:
    body = client.get("/comparisons/unemployment-vs-wages").json()
    assert body["views"][0]["shared_start"] is None
    assert body["views"][0]["latest"] is None

    data = client.get("/comparisons/unemployment-vs-wages/observations").json()
    assert data["charts"][0]["description"].endswith("There are no observations to show.")


def test_errors(client: TestClient) -> None:
    assert client.get("/comparisons/nope").status_code == 404
    assert client.get("/comparisons/nope/observations").status_code == 404
    response = client.get("/comparisons/gdp-vs-employment/observations", params={"view": "x"})
    assert response.status_code == 404
    bad_range = client.get(
        "/comparisons/cpi-vs-cash-rate/observations",
        params={"start": "2026-01-01", "end": "2025-01-01"},
    )
    assert bad_range.status_code == 422
