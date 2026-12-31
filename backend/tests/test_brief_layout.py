"""Moving charts and tables within a brief. Observation values are synthetic."""

import io
import re
import zipfile
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models import Series
from app.schemas.briefs import BriefItem, SectionId
from app.services.brief_parts import place
from tests.conftest import store_values
from tests.test_brief_series import PARTICIPATION, add, more_series
from tests.test_briefs import FIRST, GDP, SA, client, create

__all__ = ["client", "more_series"]  # the fixtures


def at(item: str, section: str, paragraph: int | None = None) -> dict[str, Any]:
    return {"item": item, "section": section, "paragraph": paragraph}


def layout(brief: dict[str, Any]) -> list[tuple[str, str, int | None]]:
    return [(i["item"], i["section"], i["paragraph"]) for i in brief["layout"]]


def move(client: TestClient, brief: dict[str, Any], *positions: dict[str, Any]) -> dict[str, Any]:
    response = client.patch(f"/briefs/{brief['id']}", json={"layout": list(positions)})
    assert response.status_code == 200, response.text
    out: dict[str, Any] = response.json()
    return out


def markdown(client: TestClient, brief: dict[str, Any]) -> str:
    response = client.get(f"/briefs/{brief['id']}/export.zip")
    return zipfile.ZipFile(io.BytesIO(response.content)).read("brief.md").decode()


ORIGINAL = [("chart-0", "trend", None), ("table-M", "trend", None)]


def test_moves_are_saved_and_can_be_reset(client: TestClient) -> None:
    brief = create(client)
    assert layout(brief) == ORIGINAL and brief["layout_changed"] is False

    moved = move(client, brief, at("table-M", "latest", 0))
    # What is not listed stays at the end of the trend section.
    assert layout(moved) == [("table-M", "latest", 0), ("chart-0", "trend", None)]
    assert moved["layout_changed"] is True
    assert client.get(f"/briefs/{brief['id']}").json() == moved
    # Other edits leave the layout alone.
    edited = client.patch(f"/briefs/{brief['id']}", json={"title": "Mine"}).json()
    assert edited["layout"] == moved["layout"]

    back = move(client, brief)
    assert layout(back) == ORIGINAL and back["layout_changed"] is False


@pytest.mark.parametrize(
    ("positions", "message"),
    [
        ([at("chart-9", "trend")], "no chart or table called 'chart-9'"),
        ([at("chart-0", "trend"), at("chart-0", "latest")], "only be in one place"),
        ([at("chart-0", "nowhere")], "section"),
        ([at("chart-0", "trend", -1)], "paragraph"),
    ],
)
def test_layouts_that_are_refused(
    client: TestClient, positions: list[dict[str, Any]], message: str
) -> None:
    brief = create(client)
    response = client.patch(f"/briefs/{brief['id']}", json={"layout": positions, "title": "No"})
    assert response.status_code == 422 and message in response.text
    assert client.get(f"/briefs/{brief['id']}").json() == brief


def test_the_layout_survives_changes_to_the_series(client: TestClient) -> None:
    brief = move(client, create(client), at("chart-0", "latest", 1))
    # A series that joins the chart appears where the chart is.
    brief = add(client, brief, PARTICIPATION)
    assert layout(brief) == [("chart-0", "latest", 1), ("table-M", "trend", None)]
    # A new chart and table start in the trend section.
    brief = add(client, brief, GDP)
    assert layout(brief) == [
        ("chart-0", "latest", 1),
        ("chart-1", "trend", None),
        ("table-M", "trend", None),
        ("table-Q", "trend", None),
    ]

    # A removed chart's place is forgotten, so another chart does not take it.
    move(client, brief, at("chart-1", "shows"), at("table-Q", "shows"), at("chart-0", "latest", 1))
    url = f"/briefs/{brief['id']}/series"
    brief = client.delete(f"{url}/{GDP}").json()
    assert layout(brief) == [("chart-0", "latest", 1), ("table-M", "trend", None)]
    brief = add(client, brief, GDP)
    assert ("chart-1", "trend", None) in layout(brief)

    # The first series can go without moving what is left.
    client.delete(f"{url}/{SA}")
    brief = client.delete(f"{url}/{GDP}").json()
    assert layout(brief) == [("chart-0", "latest", 1), ("table-M", "trend", None)]


def test_charts_split_for_many_series_move_separately(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    with seeded_factory.begin() as s:
        ids = sorted(s.scalars(select(Series.id)))
        groups = [i for i in ids if re.fullmatch(r"cpi-.*-index-[qm]", i)]
        assert len(groups) == 5  # one more than a chart has line styles
        for series_id in groups:
            store_values(s, series_id, [(date(2025, 10, 1), "100")], FIRST)
    brief = create(client, series_id=groups[0])
    for series_id in groups[1:]:
        brief = add(client, brief, series_id)
    assert [i["item"] for i in brief["layout"]] == [
        "chart-0",
        "chart-0-2",
        "table-Q",
        "table-M",
    ]
    brief = move(client, brief, at("chart-0-2", "latest"))
    assert layout(brief)[0] == ("chart-0-2", "latest", None)
    # With four series left, there is one chart again.
    brief = client.delete(f"/briefs/{brief['id']}/series/{groups[4]}").json()
    assert [i["item"] for i in brief["layout"]] == ["chart-0", "table-Q", "table-M"]


def test_the_export_follows_the_layout(client: TestClient) -> None:
    brief = create(client)
    client.patch(f"/briefs/{brief['id']}", json={"sections": {"shows": "One.\n\nTwo."}})
    move(client, brief, at("chart-0", "shows", 1), at("table-M", "suggests", 5))
    text = markdown(client, brief)
    order = [
        "## 3. Historical trend",
        "[data.csv](data.csv)",  # stays, wherever the chart goes
        "## 5. What the data shows\n\nOne.\n\n![",
        "](chart.png)\n\nTwo.",
        "## 6. What it may suggest\n\n*Not written yet.*\n\n| Period |",
        "The table shows the latest 12 of 14 periods.",
        "## 7.",
    ]
    found = [text.index(part) for part in order]
    assert found == sorted(found)
    assert text.count("](chart.png)") == 1 and text.count("| Period |") == 1


def test_place() -> None:
    def item(name: str, paragraph: int | None) -> BriefItem:
        return BriefItem(
            item=name, section=SectionId.TREND, paragraph=paragraph, kind="chart", index=0
        )

    first, middle, end, beyond = item("a", 0), item("b", 1), item("c", None), item("d", 9)
    text = "One.\n \n\nTwo,\nstill two.\n"
    assert place(text, [end, middle, beyond, first]) == [
        first,
        "One.",
        middle,
        "Two,\nstill two.",
        end,
        beyond,
    ]
    assert place(text, [end]) == [text.strip(), end]  # spacing kept
    assert place(" ", [middle]) == [middle]
    assert place("", []) == []
