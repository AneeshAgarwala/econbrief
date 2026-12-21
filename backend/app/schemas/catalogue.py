"""API contract for themes, indicators and their series."""

from datetime import date, datetime

from pydantic import BaseModel, Field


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


class IndicatorSummary(BaseModel):
    """An indicator in a list, with the latest value of its default series."""

    id: str
    name: str
    theme_id: str
    theme_name: str
    latest: LatestValue | None = Field(
        description="Null if the default series has no observations yet."
    )


class ThemeSummary(BaseModel):
    id: str
    name: str
    indicator_count: int


class ThemeDetail(BaseModel):
    id: str
    name: str
    indicators: list[IndicatorSummary]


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
    source: SourceInfo
    source_dataset: str = Field(description="ABS dataflow or RBA table.")
    source_key: str = Field(description="ABS SDMX series key or RBA series ID.")
    source_url: str = Field(description="The data file EconBrief retrieves this series from.")
    latest: LatestValue | None
    last_retrieved_at: datetime | None = Field(
        description="UTC time of the most recent retrieval that changed this series."
    )
    source_published: date | None = Field(
        description="Publication date stated by the source for that release, where given."
    )
    release_tag: str | None


class IndicatorDetail(BaseModel):
    id: str
    name: str
    description: str
    theme_id: str
    theme_name: str
    series: list[SeriesInfo] = Field(description="Default series first.")


class SearchResults(BaseModel):
    query: str
    results: list[IndicatorSummary]
