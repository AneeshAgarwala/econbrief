"""API contract for themes, indicators and their series."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.services.series_types import SeriesType
from app.services.transforms import Transformation


class SourceInfo(BaseModel):
    """The institution that publishes a series."""

    id: str = Field(examples=["ABS"])
    name: str
    licence: str
    attribution: str


class LatestValue(BaseModel):
    """The most recent observation of a series, as currently published."""

    series_id: str
    period_start: date = Field(description="First day of the period.")
    period_label: str = Field(examples=["November 2026", "September quarter 2026"])
    value: str = Field(description="Exact stored decimal value, as text.")
    display_value: str = Field(
        description="The value rounded to its published precision (half away from zero), "
        "or the exact value when the source states no precision."
    )
    decimals: int | None = Field(
        default=None, description="Published display precision, where the source states it."
    )
    unit: str
    measure: str
    frequency: str = Field(description='"M" (monthly) or "Q" (quarterly).')
    seasonal_adjustment: str
    calculated: bool = Field(
        default=False, description="True for a % change that EconBrief calculated."
    )


class IndicatorSummary(BaseModel):
    """An indicator in a list, with the latest value of its default series."""

    id: str
    name: str
    theme_id: str
    theme_name: str
    latest: LatestValue | None = Field(
        description="Null if the default series has no observations yet."
    )
    also_latest: list[LatestValue] = Field(
        description="Values to read beside the default one: the same measure at a higher "
        "frequency when it is more recent, and annual growth when only a level is published."
    )


class ThemeSummary(BaseModel):
    id: str
    name: str
    indicator_count: int


class ThemeDetail(BaseModel):
    id: str
    name: str
    indicators: list[IndicatorSummary]


class TransformationOption(BaseModel):
    """A way of showing a series: its level, or a % change (Spec.md EXPL-5)."""

    id: Transformation
    label: str = Field(examples=["Level", "% change on previous quarter"])


class SeriesInfo(BaseModel):
    """One published series of an indicator, with its provenance."""

    id: str
    name: str
    measure: str
    unit: str
    unit_multiplier: int = Field(description="Values are in units of 10^unit_multiplier.")
    frequency: str
    seasonal_adjustment: str
    is_default: bool
    subtitle: str = Field(
        description="Measure, unit, adjustment and frequency, for chart subtitles (Brand.md §6)."
    )
    source: SourceInfo
    source_dataset: str = Field(description="ABS dataflow or RBA table.")
    source_key: str = Field(description="ABS SDMX series key or RBA series ID.")
    source_url: str = Field(description="The data file EconBrief retrieves this series from.")
    source_line: str = Field(description="Citation for the series (Brand.md §3.4).")
    latest: LatestValue | None
    last_retrieved_at: datetime | None = Field(
        description="UTC time of the most recent retrieval that changed this series."
    )
    last_checked_at: datetime | None = Field(
        description="UTC time the source was last read, whether or not anything had changed."
    )
    update_due: bool = Field(
        description="True when the source has probably published a newer period than this."
    )
    citation: str = Field(description="A full reference to the series, ready to copy.")
    source_published: date | None = Field(
        description="Publication date stated by the source for that release, where given."
    )
    release_tag: str | None
    transformations: list[TransformationOption] = Field(
        description="Level first. % changes are offered only for series not already in per cent."
    )


class Reference(BaseModel):
    """An official page that guidance draws on (Spec.md GUID-4)."""

    title: str
    publisher: str
    url: str
    archive_url: str | None = Field(
        description="An archived copy of the page, when that is the version that was read."
    )


class SeriesBreak(BaseModel):
    """A known break or methodology change (Spec.md GUID-1, EXPL-6)."""

    start: date = Field(description="First period affected.")
    period_label: str
    label: str = Field(description="Short text, as shown on the chart.")
    note: str
    series_ids: list[str] = Field(description="The indicator's series that are affected.")


class Guidance(BaseModel):
    """Curated guidance for an indicator (Spec.md GUID-1 to GUID-4)."""

    definition: str
    release_timing: str
    data_origin: str | None = Field(
        description="Who produces the data, when that is not only the publisher."
    )
    context: str = Field(description="Why it matters, how it is used and its main limitation.")
    breaks: list[SeriesBreak] = Field(description="In date order; empty if none are recorded.")
    references: list[Reference]
    awaiting_review: bool = Field(
        description="True until the text has been checked against its references (GUID-3)."
    )


class IndicatorDetail(BaseModel):
    id: str
    name: str
    description: str
    theme_id: str
    theme_name: str
    series: list[SeriesInfo] = Field(description="Default series first.")
    also_latest: list[LatestValue] = Field(description="As in IndicatorSummary.")
    guidance: Guidance


class SeriesOption(BaseModel):
    """A series in the comparison picker, with the fields used to filter it (COMP-5)."""

    id: str
    name: str
    label: str = Field(description="Short name, as used for the line's direct label.")
    indicator_id: str
    indicator_name: str
    theme_id: str
    theme_name: str
    type: SeriesType
    type_label: str = Field(examples=["Annual % change"])
    unit: str
    frequency: str = Field(description='"M" (monthly) or "Q" (quarterly).')
    seasonal_adjustment: str
    subtitle: str


class SearchResults(BaseModel):
    query: str
    results: list[IndicatorSummary]


class ObservationRow(BaseModel):
    """One period's value, with the release it comes from."""

    period_start: date
    period_label: str
    value: str | None = Field(
        description="Exact stored decimal value as text. For a % change, the calculated value "
        "to 6 decimal places, or null when the comparison period has no observation."
    )
    display_value: str = Field(
        description="The value at its published precision; a % change to 1 decimal place. "
        "Empty when value is null."
    )
    release_tag: str
    compared_release_tag: str | None = Field(
        default=None,
        description="For a % change, the release of the period it is compared with.",
    )


class SeriesObservations(BaseModel):
    """A series' observations in a date range, with a ready-to-render chart."""

    series: SeriesInfo
    indicator_id: str
    indicator_name: str
    start: date | None = Field(description="Requested start, or null for the full history.")
    end: date | None = Field(description="Requested end, or null for the latest period.")
    transformation: TransformationOption
    unit: str = Field(description="Unit of the values shown: the series' unit, or % for a change.")
    subtitle: str = Field(description="Chart subtitle for the values shown (Brand.md §6).")
    note: str | None = Field(
        description="How the values were derived, when EconBrief calculated them."
    )
    observations: list[ObservationRow]
    chart: dict[str, Any] = Field(
        description="Vega-Lite spec of the chart, following Brand.md §6. The same spec is used "
        "for exports."
    )
