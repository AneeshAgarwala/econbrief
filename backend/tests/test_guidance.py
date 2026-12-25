"""Guidance content, API and chart breaks (GUID-1 to GUID-4, COMP-4, EXPL-6).

Observation values here are synthetic test inputs, not published figures.
"""

import re
from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_session
from app.main import create_app
from app.services.catalogue_data import INDICATORS
from app.services.comparisons_data import COMPARISONS
from app.services.guidance_data import GUIDANCE, REFERENCES, breaks_for
from tests.conftest import store_values

RETRIEVED = datetime(2026, 12, 18, tzinfo=UTC)
VACANCIES = "job-vacancies-sa"

# Wording that claims one thing caused another (Brand.md section 4).
CAUSAL = re.compile(r"\b(because of|led to|leads to|drove|driven by|due to|resulted in)\b", re.I)


@pytest.fixture
def client(seeded_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    with seeded_factory.begin() as s:
        store_values(
            s,
            VACANCIES,
            [
                (date(2008, 1, 1), "10"),
                (date(2008, 4, 1), "11"),
                (date(2009, 10, 1), "12"),
                (date(2010, 1, 1), "13"),
            ],
            RETRIEVED,
        )

    def override() -> Iterator[Session]:
        with seeded_factory() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    yield TestClient(app)


def test_every_indicator_has_guidance() -> None:
    assert set(GUIDANCE) == {i.id for i in INDICATORS}


@pytest.mark.parametrize("indicator", INDICATORS, ids=lambda i: i.id)
def test_guidance_meets_the_rules(indicator: Any) -> None:
    g = GUIDANCE[indicator.id]
    assert g.definition and g.release_timing
    assert 100 <= len(g.context.split()) <= 150  # GUID-2
    for text in (g.context, g.definition, *(b.note for b in g.breaks)):
        assert not CAUSAL.search(text)
    assert g.references and set(g.references) <= set(REFERENCES)
    assert [b.start for b in g.breaks] == sorted(b.start for b in g.breaks)
    frequencies = {s.id: s.frequency for s in indicator.series}
    for b in g.breaks:
        assert b.series_ids and set(b.series_ids) <= set(frequencies)
        # A break starts on the first day of a period of the series, so it lines up with data.
        assert b.start.day == 1
        assert len({frequencies[i] for i in b.series_ids}) == 1
        if frequencies[b.series_ids[0]] == "Q":
            assert b.start.month in (1, 4, 7, 10)


def test_references_are_official_pages() -> None:
    for r in REFERENCES.values():
        assert r.url.startswith(("https://www.abs.gov.au/", "https://www.rba.gov.au/"))
        if r.archive_url:
            assert r.archive_url.startswith("https://web.archive.org/web/")
            assert r.archive_url.endswith(r.url)


@pytest.mark.parametrize("comparison", COMPARISONS, ids=lambda c: c.id)
def test_comparison_notes_warn_against_causal_reading(comparison: Any) -> None:
    assert re.search(r"not (what effect|show)", comparison.context_note)
    assert not CAUSAL.search(comparison.context_note)
    assert set(comparison.references) <= set(REFERENCES)


def test_indicator_carries_its_guidance(client: TestClient) -> None:
    body = client.get("/indicators/job-vacancies").json()["guidance"]

    assert body["definition"].startswith("The number of jobs available")
    assert body["context"] == GUIDANCE["job-vacancies"].context
    assert [b["period_label"] for b in body["breaks"]] == [
        "August 2008",
        "November 2009",
        "November 2023",
    ]
    assert body["breaks"][0]["series_ids"] == [VACANCIES]
    assert body["references"][0]["publisher"] == "Australian Bureau of Statistics"
    assert body["references"][0]["archive_url"].startswith("https://web.archive.org/")
    assert body["awaiting_review"] is (GUIDANCE["job-vacancies"].reviewed_on is None)


def test_comparison_carries_its_note(client: TestClient) -> None:
    body = client.get("/comparisons/cpi-vs-cash-rate").json()

    assert "not what effect either had on the other" in body["context_note"]
    assert body["references"][0]["title"] == "Explainer: Australia's Inflation Target"


def test_breaks_are_kept_to_the_series_they_affect() -> None:
    labels = {
        a: [b.label for b in breaks_for("unemployment-rate", f"unemployment-rate-{a}")]
        for a in ("sa", "orig")
    }
    assert labels == {
        "sa": ["COVID-19 period", "Survey modernised"],
        "orig": ["Extra survey questions", "Survey modernised"],
    }


def test_cpi_breaks_cover_mortgage_interest_and_gst() -> None:
    headline = [b.label for b in breaks_for("cpi-headline", "cpi-headline-yy-q")]
    assert headline[:2] == ["Mortgage interest removed", "GST introduced"]
    for group in ("housing", "food", "transport"):
        labels = [b.label for b in breaks_for(f"cpi-{group}", f"cpi-{group}-index-q")]
        assert "GST introduced" in labels


def test_missing_periods_break_the_line(client: TestClient) -> None:
    body = client.get(f"/series/{VACANCIES}/observations").json()

    # The table and CSV hold only published periods. The chart has nulls so the line breaks.
    assert len(body["observations"]) == 4
    values = body["chart"]["data"]["values"]
    assert [(v["date"], v["value"]) for v in values] == [
        ("2008-01-01", 10),
        ("2008-04-01", 11),
        ("2008-07-01", None),
        ("2008-10-01", None),
        ("2009-01-01", None),
        ("2009-04-01", None),
        ("2009-07-01", None),
        ("2009-10-01", 12),
        ("2010-01-01", 13),
    ]
    assert "5 periods have no value and are left as a gap." in body["chart"]["description"]


def test_only_breaks_within_the_range_are_marked(client: TestClient) -> None:
    def marked(start: str) -> list[str]:
        params = {"start": start}
        chart = client.get(f"/series/{VACANCIES}/observations", params=params).json()["chart"]
        rules = [
            layer
            for layer in chart["layer"]
            if "data" in layer and layer.get("mark", {}).get("type") == "rule"
        ]
        return [v["label"] for r in rules for v in r["data"]["values"] if "label" in v]

    assert marked("2008-01-01") == ["Survey suspended", "Survey redesigned"]
    assert marked("2009-10-01") == []  # the first point shown has nothing before it
