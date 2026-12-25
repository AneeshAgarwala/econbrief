"""Drafting a section of a brief, with a fake model. Values are synthetic."""

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_drafter
from app.config import DEFAULT_LLM_MODEL, Settings, get_settings
from app.models import LlmDraft
from app.schemas.briefs import BriefDetail
from app.schemas.catalogue import SeriesObservations
from app.services.briefs import Drafter, to_markdown
from app.services.llm.claims import Claim, Draft, Figure
from app.services.llm.client import DraftingError, ModelReply
from app.services.llm.drafting import CheckedDraft
from app.services.llm.validator import check_draft
from tests.test_briefs import client, create, texts

__all__ = ["client"]  # the fixture

Series = dict[str, SeriesObservations]

RIGHT = "The rate was 5.3% in February 2026."
WRONG = "The rate was 9.9% in February 2026."


def drafter(*sentences: str) -> Drafter:
    def draft(series: Series) -> CheckedDraft:
        [data] = series.values()
        claims = []
        for text in sentences:
            shown = text.split()[3]
            figure = Figure(kind="value", shown=shown, period="February 2026", compared_with="")
            claims.append(Claim(text=text, figures=[figure]))
        reply = ModelReply(Draft(claims=claims), "maker/model-1", 0.05, 10, 5, 1.0)
        return CheckedDraft(check_draft(claims, data), reply, "draft_v1", "0" * 64)

    return draft


@pytest.fixture
def use(client: TestClient) -> Iterator[TestClient]:
    set_drafter(client, drafter(RIGHT, WRONG))
    yield client


def set_drafter(client: TestClient, value: Drafter) -> None:
    client.app.dependency_overrides[get_drafter] = lambda: value  # type: ignore[attr-defined]


def shows(brief: dict[str, object]) -> dict[str, object]:
    sections = BriefDetail.model_validate(brief).sections
    return next(s for s in sections if s.id == "shows").model_dump()


def test_only_checked_sentences_are_shown_and_the_draft_is_recorded(
    use: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    brief = create(use)
    assert shows(brief)["ai_draft"] is None
    response = use.post(f"/briefs/{brief['id']}/draft")
    assert response.status_code == 200, response.text
    section = shows(response.json())
    assert section["text"] == RIGHT
    info = section["ai_draft"]
    assert isinstance(info, dict)
    assert (info["model"], info["claims_left_out"]) == ("maker/model-1", 1)
    markdown = to_markdown(BriefDetail.model_validate(response.json()), ["c.png"], ["d.csv"])
    assert "Drafted automatically from the data, and not yet reviewed" in markdown
    assert "9.9%" not in response.text
    with seeded_factory() as s:
        [record] = s.scalars(select(LlmDraft))
        assert (record.model_id, record.prompt_version) == ("maker/model-1", "draft_v1")
        assert [bool(c["problems"]) for c in json.loads(record.claims)] == [False, True]
    # Deleting the brief deletes its drafts.
    assert use.delete(f"/briefs/{brief['id']}").status_code == 204
    with seeded_factory() as s:
        assert s.scalars(select(LlmDraft)).all() == []


@pytest.mark.parametrize("change", [{"accept_draft": True}, {"sections": {"shows": "Mine."}}])
def test_accepting_or_editing_removes_the_label_and_protects_the_text(
    use: TestClient, change: dict[str, object]
) -> None:
    url = f"/briefs/{create(use)['id']}"
    use.post(f"{url}/draft")
    assert use.post(f"{url}/draft").status_code == 200  # an untouched draft may be replaced
    saved = use.patch(url, json=change).json()
    assert shows(saved)["ai_draft"] is None
    again = use.post(f"{url}/draft")
    assert again.status_code == 409
    assert "already has your text" in again.json()["detail"]
    assert texts(use.get(url).json()) == texts(saved)


def test_text_written_while_the_model_works_is_kept(client: TestClient) -> None:
    url = f"/briefs/{create(client)['id']}"

    def slow(data: Series) -> CheckedDraft:
        client.patch(url, json={"sections": {"shows": "Mine."}})
        return drafter(RIGHT)(data)

    set_drafter(client, slow)
    assert client.post(f"{url}/draft").status_code == 409
    assert texts(client.get(url).json())["shows"] == "Mine."


def test_drafts_that_cannot_be_used(
    client: TestClient, seeded_factory: sessionmaker[Session]
) -> None:
    url = f"/briefs/{create(client)['id']}"
    set_drafter(client, drafter(WRONG))
    response = client.post(f"{url}/draft")
    assert response.status_code == 502
    assert "could be checked" in response.json()["detail"]
    with seeded_factory() as s:
        assert [d.text for d in s.scalars(select(LlmDraft))] == [""]  # still recorded

    def fails(data: Series) -> CheckedDraft:
        raise DraftingError("The request to maker/model failed")

    set_drafter(client, fails)
    assert client.post(f"{url}/draft").status_code == 502
    assert texts(client.get(url).json())["shows"] == ""
    assert client.post("/briefs/x/draft").status_code == 404


@pytest.mark.parametrize("key", ["", "test"])
def test_drafting_needs_a_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, key: str
) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", key)
    get_settings.cache_clear()
    try:
        # An unknown brief, so that nothing is sent even with a key.
        response = client.post("/briefs/x/draft")
    finally:
        get_settings.cache_clear()
    assert response.status_code == (404 if key else 503)


def test_a_blank_model_setting_means_the_default() -> None:
    assert Settings(llm_model=" ").llm_model == DEFAULT_LLM_MODEL
    assert Settings(llm_model="maker/model").llm_model == "maker/model"
