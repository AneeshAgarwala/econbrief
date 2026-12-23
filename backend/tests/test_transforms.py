"""Level and % change transformations (Spec.md EXPL-5). Values are synthetic test inputs."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.services.observations import CurrentObservation
from app.services.transforms import (
    Transformation,
    available,
    comparison_period,
    label,
    pct_changes,
)

AT = datetime(2026, 12, 1, tzinfo=UTC)


def _obs(values: list[tuple[date, str]], tag: str = "r1") -> list[CurrentObservation]:
    return [CurrentObservation(p, Decimal(v), 1, tag, AT) for p, v in values]


def test_percent_series_offer_level_only() -> None:
    assert available("%") == [Transformation.LEVEL]
    assert available("% p.a.") == [Transformation.LEVEL]
    assert available("index") == list(Transformation)
    assert available("persons ('000)") == list(Transformation)


def test_labels_name_the_comparison_basis() -> None:
    assert label(Transformation.LEVEL, "M") == "Level"
    assert label(Transformation.PREVIOUS_PERIOD, "M") == "% change on previous month"
    assert label(Transformation.PREVIOUS_PERIOD, "Q") == "% change on previous quarter"
    assert label(Transformation.YEAR_EARLIER, "Q") == "% change on a year earlier"


@pytest.mark.parametrize(
    ("period", "frequency", "transformation", "expected"),
    [
        (date(2026, 1, 1), "M", Transformation.PREVIOUS_PERIOD, date(2025, 12, 1)),
        (date(2026, 1, 1), "Q", Transformation.PREVIOUS_PERIOD, date(2025, 10, 1)),
        (date(2026, 7, 1), "Q", Transformation.PREVIOUS_PERIOD, date(2026, 4, 1)),
        (date(2026, 3, 1), "M", Transformation.YEAR_EARLIER, date(2025, 3, 1)),
        (date(2026, 1, 1), "Q", Transformation.YEAR_EARLIER, date(2025, 1, 1)),
    ],
)
def test_comparison_period(
    period: date, frequency: str, transformation: Transformation, expected: date
) -> None:
    assert comparison_period(period, frequency, transformation) == expected


def test_previous_period_change_is_exact() -> None:
    obs = _obs([(date(2026, 1, 1), "100.0"), (date(2026, 4, 1), "101.5")])

    [change] = pct_changes(obs, "Q", Transformation.PREVIOUS_PERIOD)

    assert change.period_start == date(2026, 4, 1)
    assert change.value == Decimal("1.5")


def test_year_earlier_change_matches_by_date() -> None:
    quarters = [date(2025, m, 1) for m in (1, 4, 7, 10)] + [date(2026, 1, 1)]
    obs = _obs(list(zip(quarters, ["200", "201", "202", "203", "210"], strict=True)))

    changes = pct_changes(obs, "Q", Transformation.YEAR_EARLIER)

    assert [(c.period_start, c.value) for c in changes] == [(date(2026, 1, 1), Decimal("5"))]


def test_gap_gives_no_value_rather_than_comparing_across_it() -> None:
    # March is missing, so April has no previous month to compare with.
    obs = _obs([(date(2026, 1, 1), "10"), (date(2026, 2, 1), "11"), (date(2026, 4, 1), "12")])

    changes = pct_changes(obs, "M", Transformation.PREVIOUS_PERIOD)

    assert [(c.period_start, c.value) for c in changes] == [
        (date(2026, 2, 1), Decimal("10")),
        (date(2026, 4, 1), None),
    ]
    assert changes[1].compared_release_tag is None


def test_zero_base_gives_no_value() -> None:
    obs = _obs([(date(2026, 1, 1), "1"), (date(2026, 2, 1), "0"), (date(2026, 3, 1), "5")])

    changes = pct_changes(obs, "M", Transformation.PREVIOUS_PERIOD)

    assert [c.value for c in changes] == [Decimal("-100"), None]


def test_release_of_each_compared_period_is_kept() -> None:
    obs = _obs([(date(2026, 1, 1), "10")], tag="old") + _obs([(date(2026, 2, 1), "12")], tag="new")

    [change] = pct_changes(obs, "M", Transformation.PREVIOUS_PERIOD)

    assert change.release_tag == "new"
    assert change.compared_release_tag == "old"


def test_level_is_not_a_change() -> None:
    with pytest.raises(ValueError, match="not a % change"):
        pct_changes([], "M", Transformation.LEVEL)
