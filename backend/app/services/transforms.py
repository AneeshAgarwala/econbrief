"""Basic transformations of a series: level, % change on the previous period and % change
on a year earlier (Spec.md EXPL-5).

Each % change compares a period with the period exactly one period (or one year) before
it, matched by date. If that period has no observation, the period has no value: nothing
is interpolated or filled (CLAUDE.md rule 4).

% changes are offered only for series not already in per cent (indexes and levels). A %
change of a rate or of a published % change misleads, so those series show their level
only (decision of 23 December 2026).
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from app.services.observations import CurrentObservation


class Transformation(StrEnum):
    LEVEL = "level"
    PREVIOUS_PERIOD = "pct_change_previous"
    YEAR_EARLIER = "pct_change_year"


class TransformationNotAvailableError(ValueError):
    """Raised when a % change is requested for a series already expressed in per cent."""


# Derived % changes are shown to 1 decimal place, as the ABS and RBA publish % changes
# (decision of 23 December 2026). The unrounded value keeps 6.
DISPLAY_DECIMALS = 1
UNROUNDED_DECIMALS = 6

CALCULATED_NOTE = (
    "Calculated by EconBrief from the published values. Because those values are rounded, "
    "this can differ slightly from a % change published by the source."
)

_PERIOD_NAMES = {"M": "month", "Q": "quarter"}
_MONTHS_PER_PERIOD = {"M": 1, "Q": 3}


def available(unit: str) -> list[Transformation]:
    """The transformations offered for a series with this display unit."""
    if unit.startswith("%"):
        return [Transformation.LEVEL]
    return list(Transformation)


def label(transformation: Transformation, frequency: str) -> str:
    """Names the comparison basis of a change (Brand.md §3.2)."""
    if transformation is Transformation.PREVIOUS_PERIOD:
        return f"% change on previous {_PERIOD_NAMES.get(frequency, 'period')}"
    if transformation is Transformation.YEAR_EARLIER:
        return "% change on a year earlier"
    return "Level"


def _months_back(day: date, months: int) -> date:
    index = day.year * 12 + day.month - 1 - months
    return date(index // 12, index % 12 + 1, day.day)


def comparison_period(period_start: date, frequency: str, transformation: Transformation) -> date:
    """The period a % change compares with."""
    if transformation is Transformation.YEAR_EARLIER:
        return _months_back(period_start, 12)
    return _months_back(period_start, _MONTHS_PER_PERIOD[frequency])


@dataclass(frozen=True)
class PctChange:
    period_start: date
    value: Decimal | None  # None when there is nothing to compare with
    release_tag: str
    compared_release_tag: str | None


def round_to(value: Decimal, decimals: int) -> Decimal:
    return value.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def pct_changes(
    observations: list[CurrentObservation], frequency: str, transformation: Transformation
) -> list[PctChange]:
    """Exact % changes over a series' full history, in date order. Round only for display.

    Pass the whole history, not a range: the first period of a range compares with a
    period before it. Leading periods with nothing to compare with are dropped; a missing
    value after the first calculated one is kept as None, so charts show the gap.
    """
    if transformation is Transformation.LEVEL:
        raise ValueError("A level is not a % change.")
    by_period = {o.period_start: o for o in observations}
    out: list[PctChange] = []
    for o in observations:
        before = by_period.get(comparison_period(o.period_start, frequency, transformation))
        value = None
        if before is not None and before.value != 0:
            value = (o.value - before.value) / before.value * 100
        if value is None and not out:
            continue
        out.append(
            PctChange(
                o.period_start,
                value,
                o.release_tag,
                before.release_tag if before is not None else None,
            )
        )
    return out
