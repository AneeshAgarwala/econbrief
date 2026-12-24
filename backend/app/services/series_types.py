"""The type of data a series holds, used to decide which series can be compared (COMP-5).

The type comes from the measure and unit in the verified catalogue, so nothing extra is
stored. Units alone are not enough: annual and quarterly % changes are both in %, but a
chart that mixes them misleads.
"""

from enum import StrEnum


class SeriesType(StrEnum):
    ANNUAL_CHANGE = "annual_change"
    QUARTERLY_CHANGE = "quarterly_change"
    RATE = "rate"
    INTEREST_RATE = "interest_rate"
    INDEX = "index"
    LEVEL = "level"


TYPE_LABELS = {
    SeriesType.ANNUAL_CHANGE: "Annual % change",
    SeriesType.QUARTERLY_CHANGE: "Quarterly % change",
    SeriesType.RATE: "Rates and ratios",
    SeriesType.INTEREST_RATE: "Interest rates",
    SeriesType.INDEX: "Indexes",
    SeriesType.LEVEL: "Levels",
}

_PER_CENT_MEASURES = {
    "Annual % change": SeriesType.ANNUAL_CHANGE,
    "Quarterly % change": SeriesType.QUARTERLY_CHANGE,
    "Rate": SeriesType.RATE,
    "Ratio": SeriesType.RATE,
}


def series_type(unit: str, measure: str) -> SeriesType:
    """Classify a series. An unknown combination is an error, never a guess."""
    if unit == "% p.a.":
        return SeriesType.INTEREST_RATE
    if unit == "%" and measure in _PER_CENT_MEASURES:
        return _PER_CENT_MEASURES[measure]
    if unit == "index":
        return SeriesType.INDEX
    if unit.startswith("$") or unit.endswith("('000)"):
        return SeriesType.LEVEL
    raise ValueError(f"No series type for unit {unit!r} and measure {measure!r}.")
