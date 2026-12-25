"""Drafting with a fake model. No network calls, and the values are synthetic."""

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import httpx2
import pytest
from openai import OpenAI
from sqlalchemy.orm import Session, sessionmaker

from app.compare_models import Case, read_lines, run_comparison, summary
from app.schemas.catalogue import SeriesObservations
from app.services.llm import client as llm_client
from app.services.llm.client import BASE_URL, DraftingError
from app.services.llm.drafting import PROMPT_VERSION, draft_section, model_input
from app.services.series import get_observations
from tests.conftest import store_values

GOOD = {
    "text": "The rate was 4.1% in March 2026.",
    "figures": [{"kind": "value", "shown": "4.1%", "period": "March 2026", "compared_with": ""}],
}
WRONG = {
    "text": "The rate was 9.9% in March 2026.",
    "figures": [{"kind": "value", "shown": "9.9%", "period": "March 2026", "compared_with": ""}],
}


@pytest.fixture
def data(seeded_factory: sessionmaker[Session]) -> SeriesObservations:
    with seeded_factory.begin() as s:
        values = [
            (date(2025, 3, 1), "4.0"),
            (date(2026, 1, 1), "4.3"),  # February 2026 is missing
            (date(2026, 3, 1), "4.1"),
        ]
        store_values(s, "unemployment-rate-sa", values, datetime(2026, 4, 1, tzinfo=UTC))
    with seeded_factory() as s:
        return get_observations(s, "unemployment-rate-sa", date(2026, 1, 1), None)


def fake_client(content: str, finish: str = "stop", status: int = 200) -> tuple[OpenAI, list[Any]]:
    sent: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append((dict(request.headers), json.loads(request.content)))
        message = {"role": "assistant", "content": content}
        body = {
            "id": "x",
            "object": "chat.completion",
            "created": 0,
            "model": "maker/model-1",
            "choices": [{"index": 0, "finish_reason": finish, "message": message}],
            "usage": {
                "prompt_tokens": 10,
                "completion_tokens": 5,
                "total_tokens": 15,
                "cost": 0.02,
            },
        }
        return httpx2.Response(status, json=body)

    http = httpx2.Client(transport=httpx2.MockTransport(handler))
    return OpenAI(api_key="test", base_url=BASE_URL, http_client=http, max_retries=0), sent


def test_model_input_has_only_the_figures_shown(data: SeriesObservations) -> None:
    content = json.loads(model_input(data))
    assert [v["value"] for v in content["values"]] == ["4.3%", "4.1%"]
    assert content["periods_without_a_value"] == ["February 2026"]
    assert content["comparisons"] == [
        {
            "period": "March 2026",
            "compared_with": "January 2026",
            "direction": "lower",
            "size": "0.2 percentage points",
        }
    ]


def test_only_checked_claims_are_in_the_text(data: SeriesObservations) -> None:
    client, sent = fake_client(json.dumps({"claims": [GOOD, WRONG]}))
    draft = draft_section(client, "maker/model", data)
    assert draft.text == GOOD["text"]
    assert [c.ok for c in draft.claims] == [True, False]
    assert (draft.prompt_version, len(draft.input_hash)) == (PROMPT_VERSION, 64)
    assert (draft.reply.model, draft.reply.cost_usd) == ("maker/model-1", 0.02)
    [(headers, body)] = sent
    assert body["model"] == "maker/model"
    assert body["provider"] == {"require_parameters": True}
    assert body["response_format"]["json_schema"]["strict"] is True
    assert "http-referer" not in headers  # nothing identifies the project


@pytest.mark.parametrize(
    ("content", "finish", "status", "message"),
    [
        ("not json", "stop", 200, "did not follow"),
        ("{", "length", 200, "stopped early"),
        ("", "stop", 500, "HTTP 500"),
    ],
)
def test_unusable_replies_are_errors(
    data: SeriesObservations, content: str, finish: str, status: int, message: str
) -> None:
    client, _ = fake_client(content, finish, status)
    with pytest.raises(DraftingError, match=message) as caught:
        draft_section(client, "maker/model", data)
    assert caught.value.cost_usd == (0.02 if status == 200 else 0)


def test_make_client_uses_openrouter() -> None:
    client = llm_client.make_client("test")
    assert str(client.base_url).startswith("https://openrouter.ai/")


def test_comparison_stops_at_the_limit_and_resumes(
    data: SeriesObservations, tmp_path: Path
) -> None:
    out = tmp_path / "out.jsonl"
    client, sent = fake_client(json.dumps({"claims": [GOOD, WRONG]}))
    case = Case("unemployment-rate-sa", date(2026, 1, 1))

    def run(max_usd: float) -> list[dict[str, Any]]:
        return run_comparison(
            lambda model, d: draft_section(client, model, d),
            {case: data},
            ["a/one", "b/two"],
            2,
            out,
            max_usd,
            workers=1,
        )

    run(0.05)  # US$0.02 a draft: the third takes it past the limit
    assert len(sent) == 3
    lines = run(1)
    assert len(sent) == 4  # only the missing draft was made
    assert read_lines(out) == lines
    text = summary(lines)
    assert "50.0%" in text
    assert "Total cost: US$0.08" in text


def test_comparison_records_failed_drafts(data: SeriesObservations, tmp_path: Path) -> None:
    client, _ = fake_client("not json")
    case = Case("unemployment-rate-sa", date(2026, 1, 1))
    lines = run_comparison(
        lambda model, d: draft_section(client, model, d),
        {case: data},
        ["a/one"],
        1,
        tmp_path / "out.jsonl",
        1,
    )
    assert lines[0]["error"] == "a/one did not follow the output format"
    assert lines[0]["cost_usd"] == 0.02
    assert "a/one" in summary(lines)
