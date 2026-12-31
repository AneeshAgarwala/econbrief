"""The claim checker for several series. Values are synthetic, not published figures."""

import json

import pytest

from app.schemas.catalogue import SeriesObservations, TransformationOption
from app.services.llm.claims import SeriesClaim, SeriesDraft, SeriesFigure
from app.services.llm.drafting import SERIES_PROMPT_VERSION, draft_series, series_input
from app.services.llm.validator import check_series_draft
from app.services.transforms import Transformation
from tests.test_llm_drafting import fake_client
from tests.test_llm_validator import make

JAN, FEB = "January 2025", "February 2025"


def series(values: list[str], name: str, unit: str = "%", measure: str = "Rate", frequency="M"):  # type: ignore[no-untyped-def]
    data = make(values, unit, frequency, name, f"{measure}, {unit}")
    data.series.measure = measure
    data.series.unit = unit
    data.series.seasonal_adjustment = "Original"
    data.transformation = TransformationOption(id=Transformation.LEVEL, label="Level")
    return data


DATA: dict[str, SeriesObservations] = {
    "Jobless rate": series(["4.0", "4.1"], "Jobless rate"),
    "Wider jobless rate": series(["6.5", "6.3"], "Wider jobless rate"),
    "Price growth": series(["3.0", "3.2"], "Price growth", measure="Annual % change"),
    "Wage growth": series(["3.5", "3.6"], "Wage growth", measure="Annual % change"),
    "Output": series(["100", "90"], "Output", "$ million", "Current prices"),
}


def fig(name: str, kind: str, shown: str, period: str = FEB, other: str = "") -> SeriesFigure:
    return SeriesFigure.model_validate(
        {"series": name, "kind": kind, "shown": shown, "period": period, "compared_with": other}
    )


def problems(text: str, *figures: SeriesFigure) -> str:
    [checked] = check_series_draft([SeriesClaim(text=text, figures=list(figures))], DATA)
    return "; ".join(checked.problems)


A, B = "Jobless rate", "Wider jobless rate"
A_NOW, B_NOW = fig(A, "value", "4.1%"), fig(B, "value", "6.3%")
A_UP = fig(A, "change", "0.1 percentage points", FEB, JAN)
GAP = fig(A, "difference", "2.2 percentage points", FEB, B)
BARE_GAP = fig(A, "difference", "", FEB, B)


@pytest.mark.parametrize(
    ("text", "figures"),
    [
        ("The jobless rate was 4.1% in February 2025.", [A_NOW]),
        (
            "The jobless rate was 4.1% in February 2025, 0.1 percentage points higher than the "
            "previous month.",
            [A_NOW, A_UP],
        ),
        (
            "The jobless rate was 4.1% in February 2025, while the wider jobless rate was 6.3% in "
            "February 2025.",
            [A_NOW, B_NOW],
        ),
        (
            "In February 2025, the jobless rate was 2.2 percentage points lower than the wider "
            "jobless rate.",
            [GAP],
        ),
        (
            "In February 2025, the jobless rate was 4.1%, lower than the wider jobless rate at "
            "6.3%.",
            [BARE_GAP, A_NOW, B_NOW],
        ),
        (
            "In February 2025, annual growth in price growth was 0.4 percentage points lower than "
            "annual growth in wage growth.",
            [fig("Price growth", "difference", "0.4 percentage points", FEB, "Wage growth")],
        ),
    ],
)
def test_correct_claims_pass(text: str, figures: list[SeriesFigure]) -> None:
    assert problems(text, *figures) == ""


@pytest.mark.parametrize(
    ("text", "figures", "reason"),
    [
        # Which series a figure belongs to
        ("It was 4.1% in February 2025.", [A_NOW], "does not name"),
        ("The wider jobless rate was 4.1% in February 2025.", [A_NOW], "does not name: 'Jobless"),
        ("The wider jobless rate was 4.1% in February 2025.", [B_NOW], "not declared"),
        (
            "The jobless rate was 6.3% in February 2025, while the wider jobless rate was 4.1% in "
            "February 2025.",
            [A_NOW, B_NOW],
            "not declared",
        ),
        (
            "In February 2025 the jobless rate was 4.1% and the wider jobless rate was 6.3%.",
            [A_NOW, B_NOW],
            "tied",
        ),
        ("The jobless rate was 4.1% in February 2025.", [fig("X", "value", "4.1%")], "no series"),
        (
            "The jobless rate was 4.1% in February 2025, the wider jobless rate was 6.3% in "
            "February 2025 and the jobless rate was 4.0% in January 2025.",
            [A_NOW, B_NOW, fig(A, "value", "4.0%", JAN)],
            "returns to a series",
        ),
        # Links between series
        (
            "The jobless rate was 4.1% in February 2025, following the wider jobless rate.",
            [A_NOW],
            "links series",
        ),
        (
            "The jobless rate and the wider jobless rate both rose in February 2025.",
            [A_UP],
            "links series",
        ),
        (
            "The jobless rate was 4.1% in February 2025, up from 4.0% in January 2025, higher "
            "than the wider jobless rate at 6.3% in February 2025.",
            [A_NOW, B_NOW, fig(A, "value", "4.0%", JAN), fig(A, "change", "", FEB, JAN)],
            "without a difference figure",
        ),
        # Differences
        (
            "In February 2025, the jobless rate was 2.2 percentage points higher than the wider "
            "jobless rate.",
            [GAP],
            "direction",
        ),
        (
            "In February 2025, the jobless rate was 2.3 percentage points lower than the wider "
            "jobless rate.",
            [GAP],
            "out of place",
        ),
        (
            "In February 2025, the jobless rate was 2.3 percentage points lower than the wider "
            "jobless rate.",
            [fig(A, "difference", "2.3 percentage points", FEB, B)],
            "but it is '2.2",
        ),
        (
            "In February 2025, the wider jobless rate was 2.2 percentage points lower than the "
            "jobless rate.",
            [GAP],
            "in order",
        ),
        (
            "In January 2025, the jobless rate was lower than the wider jobless rate.",
            [BARE_GAP],
            "name its period",
        ),
        (
            "In February 2025, the jobless rate was 6.3%, lower than the wider jobless rate.",
            [BARE_GAP],
            "out of place",
        ),
        (
            "In February 2025, the jobless rate was, lower down, near the wider jobless rate.",
            [BARE_GAP],
            "unclear",
        ),
        (
            "In February 2025, the jobless rate was lower because of a gap than the wider jobless "
            "rate.",
            [BARE_GAP],
            "causal",
        ),
        (
            "In February 2025, the jobless rate was the lowest, lower than the wider jobless rate.",
            [BARE_GAP],
            "highest or lowest",
        ),
        (
            "In February 2025, the jobless rate was higher than price growth.",
            [fig(A, "difference", "", FEB, "Price growth")],
            "same kind",
        ),
        (
            "In February 2025, the jobless rate was lower than output.",
            [fig(A, "difference", "", FEB, "Output")],
            "same kind",
        ),
        (
            "In March 2025, the jobless rate was lower than the wider jobless rate.",
            [fig(A, "difference", "", "March 2025", B)],
            "not every series has a value",
        ),
        (
            "In February 2025, the jobless rate was lower than the wider jobless rate.",
            [BARE_GAP, A_UP],
            "sentence of its own",
        ),
    ],
)
def test_wrong_claims_are_rejected(text: str, figures: list[SeriesFigure], reason: str) -> None:
    assert reason in problems(text, *figures)


def test_the_model_is_told_only_the_differences_it_may_state() -> None:
    content = json.loads(series_input(DATA))
    assert [s["series"] for s in content["series"]] == list(DATA)
    first, second = content["differences_between_series"]
    assert (second["series"], second["compared_with"]) == ("Price growth", "Wage growth")
    assert [first] == [
        {
            "series": A,
            "compared_with": B,
            "period": FEB,
            "direction": "lower",
            "size": "2.2 percentage points",
        }
    ]


def test_drafting_from_several_series() -> None:
    good = SeriesClaim(text="The jobless rate was 4.1% in February 2025.", figures=[A_NOW])
    bad = SeriesClaim(text="Output was 4.1% in February 2025.", figures=[A_NOW])
    client, sent = fake_client(SeriesDraft(claims=[good, bad]).model_dump_json())
    draft = draft_series(client, "maker/model", DATA)
    assert draft.text == good.text
    assert draft.prompt_version == SERIES_PROMPT_VERSION
    schema = sent[0][1]["response_format"]["json_schema"]["schema"]
    assert "difference" in json.dumps(schema)
    assert sent[0][1]["max_tokens"] == 8_000
    many = {f"Series {i}": DATA[A] for i in range(12)}
    draft_series(client, "maker/model", many)
    assert sent[-1][1]["max_tokens"] == 12_000
    assert "Naming the series" in sent[0][1]["messages"][0]["content"]
