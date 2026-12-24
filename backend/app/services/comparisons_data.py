"""The predefined comparisons (Spec.md COMP-1, §5.3.1), approved 23 December 2026.

Each comparison has one or more views. A view lists its series, each with the
transformation it is shown in, and whether the series share one axis or use two. The
rules every view must meet are checked in `comparisons.check_view` and by the tests.

Headline CPI vs trimmed mean was dropped: no original trimmed mean series is published,
and comparisons do not mix seasonal adjustments (decision of 23 December 2026).
"""

from dataclasses import dataclass
from enum import StrEnum

from app.services.transforms import Transformation


class Axes(StrEnum):
    SHARED = "shared"
    DUAL = "dual"  # shown only with a visible warning (Spec.md COMP-3)


@dataclass(frozen=True)
class MemberDef:
    series_id: str
    label: str  # short label, used for direct line labels
    transformation: Transformation = Transformation.LEVEL


@dataclass(frozen=True)
class ViewDef:
    id: str
    label: str
    members: tuple[MemberDef, ...]
    axes: Axes = Axes.SHARED


@dataclass(frozen=True)
class ComparisonDef:
    id: str
    name: str
    views: tuple[ViewDef, ...]  # the first view is the default


# Shorter names for direct line labels and Excel sheet names, where the series name is long.
SHORT_LABELS = {
    "cpi-food-index-q": "CPI, food",
    "hours-worked-sa": "Hours worked",
    "hours-worked-trend": "Hours worked",
    "household-consumption-sa": "Household consumption",
    "housing-rate-outstanding-m": "Outstanding variable rate",
    "housing-rate-standard-m": "Standard variable rate",
}


def short_label(series_id: str, name: str) -> str:
    return SHORT_LABELS.get(series_id, name)


YEAR = Transformation.YEAR_EARLIER

COMPARISONS = (
    ComparisonDef(
        "cpi-vs-cash-rate",
        "CPI inflation vs cash rate target",
        (
            ViewDef(
                "published",
                "As published",
                (
                    MemberDef("cpi-headline-yy-q", "CPI, annual % change"),
                    MemberDef("cash-rate-target-m", "Cash rate target"),
                ),
            ),
        ),
    ),
    ComparisonDef(
        "unemployment-vs-wages",
        "Unemployment rate vs Wage Price Index growth",
        (
            ViewDef(
                "published",
                "As published",
                (
                    MemberDef("unemployment-rate-sa", "Unemployment rate"),
                    MemberDef("wpi-yy-q", "WPI, annual % change"),
                ),
            ),
        ),
    ),
    ComparisonDef(
        "cash-rate-vs-housing-rates",
        "Cash rate target vs variable housing lending rates",
        (
            ViewDef(
                "published",
                "As published",
                (
                    MemberDef("cash-rate-target-m", "Cash rate target"),
                    MemberDef("housing-rate-standard-m", "Standard variable rate"),
                    MemberDef("housing-rate-outstanding-m", "Outstanding variable rate"),
                ),
            ),
        ),
    ),
    ComparisonDef(
        "gdp-vs-employment",
        "Real GDP growth vs employment growth",
        (
            ViewDef(
                "annual-change",
                "Annual % change",
                (
                    MemberDef("gdp-real-level-sa", "Real GDP", YEAR),
                    MemberDef("employment-sa", "Employment", YEAR),
                ),
            ),
            ViewDef(
                "levels",
                "Levels, two axes",
                (
                    MemberDef("gdp-real-level-sa", "Real GDP"),
                    MemberDef("employment-sa", "Employment"),
                ),
                Axes.DUAL,
            ),
        ),
    ),
)
