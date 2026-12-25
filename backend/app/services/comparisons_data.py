"""The predefined comparisons (Spec.md COMP-1, §5.3.1), approved 23 December 2026.

Each comparison has one or more views. A view lists its series, each with the
transformation it is shown in, and whether the series share one axis or use two. The
rules every view must meet are checked in `comparisons.check_view` and by the tests.

Headline CPI vs trimmed mean was dropped: no original trimmed mean series is published,
and comparisons do not mix seasonal adjustments (decision of 23 December 2026).
"""

from dataclasses import dataclass
from datetime import date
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
    # Why the series are compared, and a warning against causal reading (COMP-4). Drafted
    # from `references` (keys of guidance_data.REFERENCES). Set `reviewed_on` to approve it.
    context_note: str
    references: tuple[str, ...]
    reviewed_on: date | None = None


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
        "These series are often compared because the Reserve Bank of Australia (RBA) sets the "
        "cash rate target with the aim of keeping annual CPI inflation between 2 and 3%. The "
        "chart shows how the two have moved, and not what effect either had on the other. "
        "Decisions look ahead and weigh many other factors, and policy takes time to affect "
        "the economy. Inflation also changes for reasons unrelated to interest rates. The gap "
        "between the lines is not a measure of the real interest rate that borrowers face. Until "
        "the June quarter 1998, the CPI included mortgage interest charges, so interest rates "
        "were then part of the CPI itself.",
        ("rba-target", "rba-cash-rate", "rba-transmission", "rba-cpi-1998"),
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
        "These series are often compared because economists expect wages to grow more slowly "
        "when many people are competing for jobs. The chart shows how the two have moved, and "
        "does not show that one caused the other. Wage growth also reflects expected "
        "inflation, award decisions and agreements that last several years, so it can respond "
        "late or not at all. The unemployment rate leaves out people who want more hours. The "
        "underemployment rate adds that part of the picture.",
        ("rba-unemployment", "rba-full-employment", "abs-wpi"),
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
        "These series are often compared to see how changes in the cash rate reach home "
        "borrowers. The cash rate has a strong influence on lending rates, but it is not the "
        "only one. Banks' other funding costs, competition and the risk of loans also matter, "
        "so the gap between the lines changes over time. That gap is not the banks' profit "
        "margin. The standard variable rate is an advertised rate, while the outstanding rate "
        "is what existing borrowers pay on average. Movement at the same time does not show "
        "that one change caused another.",
        ("rba-transmission", "rba-funding", "rba-lending-box"),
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
        "These series are often compared to see whether output and jobs are growing together. "
        "When output grows faster than employment, each worker is producing more on average, "
        "or people are working longer hours. The chart does not show which. It also does not "
        "show that growth in one caused growth in the other. The two come from different "
        "sources: the national accounts and a household survey. Both are revised, so the "
        "latest periods can change. Real GDP is quarterly and employment is monthly, and each "
        "is shown at its own frequency.",
        ("rba-growth", "abs-na", "abs-lf"),
    ),
)
