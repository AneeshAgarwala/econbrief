"""API contract for predefined and chosen comparisons (Spec.md COMP-1 to COMP-3, COMP-5)."""

from datetime import date
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.catalogue import ObservationRow, Reference, SeriesInfo, TransformationOption
from app.services.comparisons_data import Axes


class ComparisonSummary(BaseModel):
    """A comparison in a list, e.g. on the page of an indicator it includes."""

    id: str
    name: str
    labels: list[str] = Field(description="Short labels of the series in the default view.")


class ComparisonMember(BaseModel):
    """One series in a comparison view, with the transformation it is shown in."""

    label: str = Field(description="Short label, used for the line's direct label.")
    indicator_id: str
    indicator_name: str
    series: SeriesInfo
    transformation: TransformationOption
    unit: str = Field(description="Unit of the values shown: the series' unit, or % for a change.")
    subtitle: str = Field(description="Measure, unit, adjustment and frequency of the values.")
    note: str | None = Field(description="How the values were derived, when EconBrief did so.")


class ComparisonView(BaseModel):
    id: str
    label: str
    axes: Axes = Field(description="One shared axis, or two axes (shown with a warning).")
    members: list[ComparisonMember]
    shared_start: date | None = Field(
        description="First period from which every series has a value: the default range start."
    )
    latest: date | None = Field(description="Latest period of any series in the view.")
    warning: str | None = Field(description="Shown with a dual-axis view (Spec.md COMP-3).")
    frequency_note: str | None = Field(
        description="Says that each series is shown at its own frequency, when they differ."
    )


class ComparisonDetail(BaseModel):
    id: str
    name: str
    views: list[ComparisonView] = Field(description="The default view first.")
    context_note: str = Field(
        description="Why the series are compared, and a warning against causal reading (COMP-4). "
        "For chosen series (COMP-5), a fixed warning."
    )
    references: list[Reference] = Field(description="Official pages the note draws on.")
    awaiting_review: bool = Field(
        description="True until the note has been checked against its references (GUID-3)."
    )


class TableColumn(BaseModel):
    label: str
    unit: str
    subtitle: str


class TableRow(BaseModel):
    period_start: date
    period_label: str
    values: list[str | None] = Field(
        description="One for each column, as displayed and without its unit. Null if no value."
    )


class CombinedTable(BaseModel):
    """Series of one frequency side by side, matched by period. Nothing is resampled."""

    frequency: str
    columns: list[TableColumn]
    rows: list[TableRow] = Field(description="Newest first.")
    total_periods: int = Field(description="Periods in the range, when only the latest are given.")


class MemberObservations(BaseModel):
    """A member's values in the range, at its own frequency (Spec.md COMP-2)."""

    label: str
    series_id: str
    observations: list[ObservationRow]


class ComparisonObservations(BaseModel):
    id: str
    name: str
    view: ComparisonView
    start: date | None
    end: date | None
    members: list[MemberObservations] = Field(description="In the order of view.members.")
    charts: list[dict[str, Any]] = Field(
        description="Vega-Lite specs (Brand.md §6): one, or one for every four series."
    )
    tables: list[CombinedTable] = Field(description="One for each frequency.")
