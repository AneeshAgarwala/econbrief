"""Briefs with several series. Observation values are synthetic, not published figures."""

import io
import json
import zipfile
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.models import Brief
from app.services.llm.client import ModelReply
from app.services.llm.drafting import CheckedDraft
from app.services.llm.validator import check_draft
from tests.conftest import store_values
from tests.test_brief_drafting import RIGHT, Series, drafter, set_drafter
from tests.test_briefs import FIRST, GDP, LATER, SA, client, create, texts

__all__ = ["client"]  # the fixture

PARTICIPATION = "participation-rate-sa"
TREND = "unemployment-rate-trend"


@pytest.fixture(autouse=True)
def more_series(client: TestClient, seeded_factory: sessionmaker[Session]) -> None:
    with seeded_factory.begin() as s:
        months = [date(2025 + m // 12, m % 12 + 1, 1) for m in range(14)]
        for series_id in (PARTICIPATION, TREND, "underemployment-rate-sa"):
            store_values(s, series_id, [(m, "67.0") for m in months], FIRST)
        store_values(s, "cash-rate-target-m", [(m, "4.35") for m in months], FIRST, decimals=2)
        store_values(s, "cpi-headline-yy-q", [(date(2025, 10, 1), "3.8")], FIRST)


def add(client: TestClient, brief: dict[str, Any], series_id: str, **extra: str) -> dict[str, Any]:
    body = {"series_id": series_id, **extra}
    response = client.post(f"/briefs/{brief['id']}/series", json=body)
    assert response.status_code == 200, response.text
    out: dict[str, Any] = response.json()
    return out


def names(brief: dict[str, Any]) -> list[str]:
    return [s["label"] for s in brief["series"]]


def test_a_comparable_series_joins_the_chart_and_table(client: TestClient) -> None:
    brief = add(client, create(client), PARTICIPATION)
    assert names(brief) == ["Unemployment rate", "Participation rate"]
    assert brief["title"] == "Unemployment rate and Participation rate: February 2026"
    [chart] = brief["charts"]
    assert chart["title"]["text"] == "Unemployment rate vs Participation rate"
    [table] = brief["tables"]
    assert table["rows"][0]["values"] == ["5.3", "67.0"]
    assert (len(table["rows"]), table["total_periods"]) == (12, 14)


def test_other_series_get_their_own_chart_and_table(client: TestClient) -> None:
    brief = add(client, create(client), GDP)
    brief = add(client, brief, GDP, transform="pct_change_previous")
    assert names(brief) == [
        "Unemployment rate",
        "Real GDP (level)",
        "Real GDP (% change on previous period)",
    ]
    assert len(brief["charts"]) == 3  # a rate, a dollar amount and a % change
    assert [t["frequency"] for t in brief["tables"]] == ["M", "Q"]
    assert len(brief["tables"][1]["columns"]) == 2


def test_there_is_no_limit_on_series(client: TestClient) -> None:
    brief = create(client)
    for series_id in (PARTICIPATION, "underemployment-rate-sa", TREND, "cash-rate-target-m", GDP):
        brief = add(client, brief, series_id)
    assert len(brief["series"]) == 6
    assert "Unemployment rate (trend)" in names(brief)
    assert brief["title"].startswith("Unemployment rate (seasonally adjusted) and 5 other series")


def test_generated_text_covers_every_series_and_edits_are_kept(client: TestClient) -> None:
    brief = create(client)
    url = f"/briefs/{brief['id']}"
    client.patch(url, json={"title": "Mine", "sections": {"latest": "Edited.", "suggests": "Me."}})
    brief = add(client, brief, TREND)
    text = texts(brief)
    assert brief["title"] == "Mine"
    assert (text["latest"], text["suggests"]) == ("Edited.", "Me.")
    [latest] = [s for s in brief["sections"] if s["id"] == "latest"]
    assert latest["edited"] is True
    assert (
        "Unemployment rate (trend):\n\nThe latest value shown is 67.0%" in latest["generated_text"]
    )
    # Two series of one indicator share its definition and references.
    assert text["overview"].count("Unemployed people as a percentage") == 1
    assert text["sources"].count("Explainer: Full Employment") == 1
    assert text["sources"].count("via EconBrief") == 2
    assert text["sources"].count("Licence:") == 1
    assert "do not show that one causes the other" in text["context"]


def test_saved_figures_stay_when_a_series_is_added(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    brief = create(client)
    with seeded_factory.begin() as s:
        store_values(s, SA, [(date(2026, 2, 1), "9.9")], LATER)
    brief = add(client, brief, PARTICIPATION)
    assert brief["tables"][0]["rows"][0]["values"] == ["5.3", "67.0"]
    assert brief["data_changed"] is True


def test_removing_series(client: TestClient) -> None:
    single = create(client)
    url = f"/briefs/{single['id']}"
    add(client, single, PARTICIPATION)
    back = client.delete(f"{url}/series/{PARTICIPATION}").json()
    assert {**back, "updated_at": 0} == {**single, "updated_at": 0}

    add(client, single, GDP, transform="pct_change_previous")
    # The first series can go too: the next one takes its place.
    left = client.delete(f"{url}/series/{SA}").json()
    assert names(left) == ["Real GDP"] and left["indicator_id"] == "gdp-real"
    assert client.delete(f"{url}/series/{GDP}").status_code == 404  # only as a % change
    params = {"transform": "pct_change_previous"}
    last = client.delete(f"{url}/series/{GDP}", params=params)
    assert last.status_code == 422 and "at least one series" in last.json()["detail"]


@pytest.mark.parametrize(
    ("body", "status", "message"),
    [
        ({"series_id": SA}, 422, "already in the brief"),
        ({"series_id": "nope"}, 404, "No series"),
        ({"series_id": PARTICIPATION, "transform": "pct_change_year"}, 422, "level only"),
        ({"series_id": "hours-worked-sa"}, 422, "no observations of"),
    ],
)
def test_series_that_cannot_be_added(
    client: TestClient, body: dict[str, str], status: int, message: str
) -> None:
    brief = create(client)
    response = client.post(f"/briefs/{brief['id']}/series", json=body)
    assert response.status_code == status and message in response.json()["detail"]


def test_a_brief_from_chosen_series(client: TestClient) -> None:
    body = {"series": [SA, PARTICIPATION], "view": "published", "start": "2025-06-01"}
    response = client.post("/briefs/from-comparison", json=body)
    assert response.status_code == 201, response.text
    assert names(response.json()) == ["Unemployment rate", "Participation rate"]
    assert response.json()["tables"][0]["total_periods"] == 9
    for bad, status in (
        ({"series": [SA, GDP]}, 422),
        ({"series": [SA]}, 422),
        ({"series": [SA, "nope"]}, 404),
        ({"comparison_id": "nope"}, 404),
        ({"series": [SA, PARTICIPATION], "view": "x"}, 404),
    ):
        assert client.post("/briefs/from-comparison", json=bad).status_code == status


def test_a_brief_keeps_the_chart_of_its_comparison(client: TestClient) -> None:
    body = {"comparison_id": "cpi-vs-cash-rate"}
    brief = client.post("/briefs/from-comparison", json=body).json()
    assert names(brief) == ["CPI, annual % change", "Cash rate target"]
    assert len(brief["charts"]) == 1  # though they are different kinds of percentage
    assert [t["frequency"] for t in brief["tables"]] == ["Q", "M"]


def test_export_has_every_series(client: TestClient) -> None:
    brief = add(client, create(client), PARTICIPATION)
    brief = add(client, brief, GDP)
    response = client.get(f"/briefs/{brief['id']}/export.zip")
    files = zipfile.ZipFile(io.BytesIO(response.content))
    assert set(files.namelist()) == {
        "brief.md",
        "chart-1.png",
        "chart-1.svg",
        "chart-2.png",
        "chart-2.svg",
        f"data-1-{SA}.csv",
        f"data-2-{PARTICIPATION}.csv",
        f"data-3-{GDP}.csv",
    }
    text = files.read("brief.md").decode()
    assert "| Period | Unemployment rate (%) | Participation rate (%) |" in text
    assert "| February 2026 | 5.3 | 67.0 |" in text
    assert "](chart-1.png)" in text and "](chart-2.png)" in text


def test_a_brief_saved_before_series_could_be_added_still_opens(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    brief = create(client)
    with seeded_factory.begin() as s:
        record = s.get(Brief, brief["id"])
        assert record is not None
        snapshot = json.loads(record.snapshot)
        kept = {k: snapshot[k] for k in ("data", "generated", "guidance_awaiting_review")}
        record.snapshot = json.dumps(kept)
    assert client.get(f"/briefs/{brief['id']}").json() == brief


def test_an_unreviewed_draft_is_cleared_when_a_series_is_removed(client: TestClient) -> None:
    brief = create(client)
    url = f"/briefs/{brief['id']}"
    set_drafter(client, drafter(RIGHT))
    assert texts(client.post(f"{url}/draft").json())["shows"] == RIGHT
    assert texts(add(client, brief, PARTICIPATION))["shows"] == RIGHT
    assert texts(client.delete(f"{url}/series/{PARTICIPATION}").json())["shows"] == ""

    client.patch(url, json={"sections": {"shows": "Mine."}})
    add(client, brief, PARTICIPATION)
    assert texts(client.delete(f"{url}/series/{PARTICIPATION}").json())["shows"] == "Mine."


def test_a_draft_is_dropped_if_the_series_change_meanwhile(client: TestClient) -> None:
    brief = create(client)

    def slow(series: Series) -> CheckedDraft:
        add(client, brief, PARTICIPATION)
        return drafter(RIGHT)(series)

    set_drafter(client, slow)
    response = client.post(f"/briefs/{brief['id']}/draft")
    assert response.status_code == 409 and "series changed" in response.json()["detail"]


def test_the_model_is_given_every_series_by_name(client: TestClient) -> None:
    brief = add(client, create(client), PARTICIPATION)
    given: list[Series] = []

    def draft(series: Series) -> CheckedDraft:
        given.append(series)
        one = {"any": next(iter(series.values()))}
        result = drafter(RIGHT)(one)
        reply: ModelReply = result.reply
        return CheckedDraft(check_draft([], one["any"]) + result.claims, reply, "v", "0")

    set_drafter(client, draft)
    assert client.post(f"/briefs/{brief['id']}/draft").status_code == 200
    assert list(given[0]) == ["Unemployment rate", "Participation rate"]
