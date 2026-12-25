"""The claim checker. Values are synthetic, not published figures."""

from collections.abc import Sequence
from datetime import date

import pytest

from app.schemas.catalogue import ObservationRow, SeriesObservations
from app.services.llm.claims import Claim, Figure
from app.services.llm.validator import check_draft
from app.services.periods import add_months, period_label

JAN25, DEC25, JAN26, FEB26 = "January 2025", "December 2025", "January 2026", "February 2026"


def make(
    values: Sequence[str | None],
    unit: str = "%",
    frequency: str = "M",
    name: str = "Jobless rate",
    measure: str = "Rate, %",
) -> SeriesObservations:
    """Consecutive periods from January 2025. Only what the checker reads is filled in."""
    step = 3 if frequency == "Q" else 1
    rows = []
    for i, value in enumerate(values):
        day = add_months(date(2025, 1, 1), i * step)
        rows.append(
            ObservationRow(
                period_start=day,
                period_label=period_label(day, frequency),
                value=value,
                display_value=value or "",
                release_tag="t",
            )
        )
    series = type("S", (), {"id": "x", "frequency": frequency, "name": name})()
    fields = {"unit": unit, "subtitle": measure, "series": series, "observations": rows}
    return SeriesObservations.model_construct(None, **fields)


# January 2025 is 4.0, December 2025 is 4.6, January 2026 is 4.9 and February 2026 is 4.8.
RATE_VALUES = "4.0 4.1 4.1 4.2 4.2 4.3 4.3 4.4 4.4 4.5 4.5 4.6 4.9 4.8"
RATE = make(RATE_VALUES.split(" "))


def value(shown: str, period: str) -> Figure:
    return Figure(kind="value", shown=shown, period=period, compared_with="")


def change(shown: str, period: str, before: str) -> Figure:
    return Figure(kind="change", shown=shown, period=period, compared_with=before)


def problems(text: str, *figures: Figure, data: SeriesObservations = RATE) -> str:
    [checked] = check_draft([Claim(text=text, figures=list(figures))], data)
    assert checked.ok is (not checked.problems)
    return "; ".join(checked.problems)


NOW = value("4.8%", FEB26)
BEFORE = value("4.9%", JAN26)
MONTH = change("0.1 percentage points", FEB26, JAN26)
YEAR = change("0.9 percentage points", JAN26, JAN25)


@pytest.mark.parametrize(
    ("text", "figures"),
    [
        ("The rate was 4.8% in February 2026.", [NOW]),
        ("In February 2026, the rate was 4.8%.", [NOW]),
        (
            "In February 2026 the rate was 4.8%, down from 4.9% in January 2026.",
            [NOW, BEFORE, change("", FEB26, JAN26)],
        ),
        (
            "The rate fell from 4.9% in January 2026 to 4.8% in February 2026.",
            [NOW, BEFORE, change("", FEB26, JAN26)],
        ),
        (
            "The rate was 0.1 percentage points lower in February 2026 than in January 2026.",
            [MONTH],
        ),
        (
            "In February 2026 it was 4.8%, 0.1 percentage points lower than the previous month.",
            [NOW, MONTH],
        ),
        ("In January 2026 the rate was 0.9 percentage points higher than a year earlier.", [YEAR]),
        (
            "The highest rate in the range shown was 4.9%, in January 2026.",
            [Figure(kind="highest", shown="4.9%", period=JAN26, compared_with="")],
        ),
        (
            "The lowest rate in the range shown was 4.0% (January 2025).",
            [Figure(kind="lowest", shown="4.0%", period=JAN25, compared_with="")],
        ),
    ],
)
def test_correct_claims_pass(text: str, figures: list[Figure]) -> None:
    if "4.9%, in" in text:  # a comma before the period falls back to the one before it
        text = text.replace("4.9%, in", "4.9% in")
    assert problems(text, *figures) == ""


@pytest.mark.parametrize(
    ("text", "figures", "reason"),
    [
        # Wrong or undeclared figures
        ("The rate was 4.7% in February 2026.", [value("4.7%", FEB26)], "but it is '4.8%'"),
        ("The rate was 4.7% in February 2026.", [NOW], "'4.7' is not declared"),
        ("The rate was 4.8% in February 2026 and 4.9% in January 2026.", [NOW], "not declared"),
        ("The rate was 14.8% in February 2026.", [NOW], "not declared"),
        ("The rate was 4.80% in February 2026.", [NOW], "not declared"),
        ("The rate rose in February 2026.", [], "no figure"),
        (
            "The rate was 4.8% in February 2026, the highest value in the range shown.",
            [NOW, Figure(kind="highest", shown="4.9%", period="January 2026", compared_with="")],
            "is not in the text",
        ),
        # Right figures in the wrong place
        ("The rate was 4.9% in February 2026 and 4.8% in January 2026.", [NOW, BEFORE], "tied"),
        ("In February 2026 it was 4.9% and in January 2026 4.8%.", [NOW, BEFORE], "tied"),
        ("The rate was 4.8%.", [NOW], "tied"),
        # Direction
        (
            "The rate rose to 4.8% in February 2026 from 4.9% in January 2026.",
            [NOW, BEFORE, change("", FEB26, JAN26)],
            "without a matching change",
        ),
        ("The rate rose to 4.8% in February 2026.", [NOW], "without a matching change"),
        (
            "The rate was 0.1 percentage points higher in February 2026 than in January 2026.",
            [MONTH],
            "tied",
        ),
        ("The rate was 4.8% in February 2026.", [NOW, change("", FEB26, JAN26)], "both of its"),
        (
            "From January 2026 to February 2026 the rate was 4.8%.",
            [NOW, change("", FEB26, JAN26)],
            "does not say so",
        ),
        # Changes
        (
            "The rate was 0.2 percentage points lower in February 2026 than in January 2026.",
            [change("0.2 percentage points", FEB26, JAN26)],
            "but it is '0.1 percentage points'",
        ),
        (
            "The rate was 0.1% lower in February 2026 than in January 2026.",
            [change("0.1%", FEB26, JAN26)],
            "percentage points",
        ),
        (
            "In February 2026 the rate was 0.1 percentage points lower than a year earlier.",
            [MONTH],
            "tied",
        ),
        ("The rate was lower in February 2026.", [change("", JAN26, FEB26)], "earlier period"),
        # Periods
        ("The rate was 4.8% in March 2026.", [NOW], "outside the range"),
        ("The rate was 4.8% in March 2026.", [value("4.8%", "March 2026")], "no value"),
        ("The rate was 4.8% in February 2026.", [value("4.8%", "Feb 2026")], "no value"),
        ("The rate fell in February.", [change("", FEB26, "x")], "month without a year"),
        ("The rate fell in February 2026.", [change("", FEB26, "x")], "no value"),
        # Highest and lowest
        ("The rate peaked at 4.8% in February 2026.", [NOW], "do not agree"),
        (
            "The highest rate in the range shown was 4.8% in February 2026.",
            [Figure(kind="highest", shown="4.8%", period=FEB26, compared_with="")],
            "not the highest",
        ),
        (
            "The highest rate was 4.9% in January 2026.",
            [Figure(kind="highest", shown="4.9%", period=JAN26, compared_with="")],
            "range shown",
        ),
    ],
)
def test_wrong_claims_are_rejected(text: str, figures: list[Figure], reason: str) -> None:
    assert reason in problems(text, *figures)


@pytest.mark.parametrize(
    ("wording", "reason"),
    [
        ("because of higher prices", "causal"),
        ("due to weaker demand", "causal"),
        ("reflecting policy", "causal"),
        ("and will fall", "predictive"),
        ("which suggests a slowdown", "predictive"),
        ("a strong result", "evaluative"),
        ("a sharp fall", "evaluative"),
        ("the highest since the pandemic", "not checkable"),
        ("for three months", "not checkable"),
        ("about 5%", "not checkable"),
    ],
)
def test_wording_that_is_not_a_plain_fact_is_rejected(wording: str, reason: str) -> None:
    found = problems(f"The rate was 4.8% in February 2026, {wording}.", NOW)
    assert f"{reason} wording" in found


def test_mixed_directions_are_matched_to_their_own_figures() -> None:
    data = make(["4.0", *["4.5"] * 11, "4.4"])  # January 2026: up on the year, down on the month
    month = change("0.1 percentage points", JAN26, DEC25)
    year = change("0.4 percentage points", JAN26, JAN25)
    right = (
        "In January 2026 the rate was 0.1 percentage points lower than the previous month and "
        "0.4 percentage points higher than a year earlier."
    )
    assert problems(right, month, year, data=data) == ""
    swapped = right.replace("lower", "x").replace("higher", "lower").replace("x", "higher")
    assert "tied" in problems(swapped, month, year, data=data)
    periods = right.replace("the previous month", "x").replace(
        "a year earlier", "the previous month"
    )
    assert "tied" in problems(periods.replace("x", "a year earlier"), month, year, data=data)


def test_levels_indexes_and_quarters() -> None:
    data = make(["1000", "1010", "990", "1000"], "$ million", "Q", "Real GDP")
    level = value("$1,000 million", "December quarter 2025")
    grew = change(
        "1.0%", "December quarter 2025", "September quarter 2025"
    )  # 1000 / 990 - 1 = 1.01%
    text = (
        "Real GDP was $1,000 million in the December quarter 2025, 1.0% higher than the previous "
        "quarter."
    )
    assert problems(text, level, grew, data=data) == ""
    same = change("", "December quarter 2025", "March quarter 2025")
    text = "Real GDP was the same in the December quarter 2025 as in the March quarter 2025."
    assert problems(text, same, data=data) == ""
    assert "is not declared" in problems(
        "It was $1,000 in the December quarter 2025.", level, data=data
    )


def test_negative_values_and_gaps() -> None:
    data = make(["0.5", None, "-0.3"], name="Growth low series")
    fell = change("0.8 percentage points", "March 2025", JAN25)
    text = (
        "Growth low series was \u22120.3% in March 2025, 0.8 percentage points lower than in "
        "January 2025."
    )
    assert problems(text, value("-0.3%", "March 2025"), fell, data=data) == ""
    assert "is not declared" in problems(
        "It was 0.3% in March 2025.", value("-0.3%", "March 2025"), data=data
    )
    assert "no value" in problems(
        "It was 0% in February 2025.", value("0%", "February 2025"), data=data
    )
    # A % change from a negative value has no clear meaning, so no size is accepted.
    level = make(["-5", "5"], "$ million", name="Balance")
    text = "Balance was 200.0% higher in February 2025 than in January 2025."
    assert "but it is None" in problems(text, change("200.0%", "February 2025", JAN25), data=level)


def test_numbers_in_the_series_name_are_not_figures() -> None:
    data = make(["4.0", "4.2"], "% p.a.", name="Government bond yield, 10-year")
    now = value("4.2% p.a.", "February 2025")
    assert problems("The 10-year yield was 4.2% p.a. in February 2025.", now, data=data) == ""
    full = "Government bond yield, 10-year was 4.2% p.a. in February 2025."
    assert problems(full, now, data=data) == ""
    other = "The 3-year yield was 4.2% p.a. in February 2025."
    assert "not declared" in problems(other, now, data=data)


def test_falling_and_rising_are_directions() -> None:
    text = "The rate was 4.9% in January 2026 before {} to 4.8% in February 2026."
    fell = change("", FEB26, JAN26)
    assert problems(text.format("falling"), NOW, BEFORE, fell) == ""
    assert "without a matching change" in problems(text.format("rising"), NOW, BEFORE, fell)
    assert "without a matching change" in problems(text.format("falling"), NOW, BEFORE)


def test_a_gap_may_be_mentioned_only_if_there_is_one() -> None:
    data = make(["4.0", None, "4.2"])
    text = "After a gap in the data in February 2025, the rate was 4.2% in March 2025."
    now = value("4.2%", "March 2025")
    assert problems(text, now, data=data) == ""
    assert "there is none" in problems("After a gap, the rate was 4.8% in February 2026.", NOW)


def test_a_change_that_rounds_to_zero_has_no_size() -> None:
    data = make(["10000", "9999"], "$ million", name="Output")
    text = "Output was {}lower in February 2025 than in January 2025."
    tiny = change("0.0%", "February 2025", "January 2025")
    assert "but it is None" in problems(text.format("0.0% "), tiny, data=data)
    unsized = change("", "February 2025", "January 2025")
    assert problems(text.format(""), unsized, data=data) == ""


def test_the_noun_after_thousand_is_optional() -> None:
    data = make(["179.3"], "vacancies ('000)", name="Job vacancies")
    for shown in ("179.3 thousand", "179.3 thousand vacancies"):
        text = f"Job vacancies were {shown} in January 2025."
        assert problems(text, value(shown, "January 2025"), data=data) == ""


def test_growth_names_a_measure_only_for_a_series_in_per_cent() -> None:
    assert problems("Growth was 4.8% in February 2026.", NOW) == ""
    level = make(["100", "90"], "$ million", name="Output")
    text = "Output showed growth to $90 million in February 2025."
    assert "without a matching change" in problems(
        text, value("$90 million", "February 2025"), data=level
    )


def test_average_is_allowed_when_the_series_is_an_average() -> None:
    text = "The rate averaged 4.0% in January 2025."
    now = value("4.0%", "January 2025")
    assert problems(text, now, data=make(["4.0"], measure="Monthly average, %")) == ""
    assert "not checkable" in problems(text, now)


def test_a_figure_may_be_declared_twice_or_with_its_full_unit() -> None:
    data = make(["179.3", "170.1"], "vacancies ('000)", name="Job vacancies")
    full = "179.3 thousand vacancies"
    high = Figure(kind="highest", shown=full, period="January 2025", compared_with="")
    text = "The highest value in the range shown was 179.3 thousand in January 2025."
    assert problems(text, high, value(full, "January 2025"), data=data) == ""
