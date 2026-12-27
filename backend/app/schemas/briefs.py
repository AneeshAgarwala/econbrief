"""API contract for indicator briefs (Spec.md BRIEF-1 to BRIEF-8)."""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.schemas.catalogue import SeriesObservations
from app.schemas.comparisons import CombinedTable
from app.services.transforms import Transformation

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
SectionText = Annotated[str, StringConstraints(max_length=20_000)]


class SectionId(StrEnum):
    """The fixed template, in order (Spec.md §5.5.1)."""

    OVERVIEW = "overview"
    LATEST = "latest"
    TREND = "trend"
    CONTEXT = "context"
    SHOWS = "shows"
    SUGGESTS = "suggests"
    LIMITATIONS = "limitations"
    SOURCES = "sources"


class ItemPosition(BaseModel):
    """Where a chart or table sits in a brief (Spec.md BRIEF-8)."""

    item: str = Field(description="The ID of a chart or table, e.g. 'chart-0' or 'table-Q'.")
    section: SectionId
    paragraph: int | None = Field(
        default=None,
        ge=0,
        description="How many of the section's paragraphs come before it. Null, or more than "
        "there are, puts it at the end.",
    )


class BriefItem(ItemPosition):
    """A chart or table with its position. Items in the same place are in the order listed."""

    kind: Literal["chart", "table"]
    index: int = Field(description="Its place in the brief's `charts` or `tables`.")


class BriefPart(BaseModel):
    """One series of a brief, with its figures and the text generated from them."""

    data: SeriesObservations
    generated: dict[SectionId, str]
    guidance_awaiting_review: bool
    label: str | None = None  # a short name given by a comparison
    chart: int = 0  # parts with the same number share a chart


class BriefSnapshot(BriefPart):
    """What a brief was built from: this series, and any others added. Stored as JSON.

    Series can be added and removed, but the figures of a series never change.

    Saved briefs are read back with this model, so a field added to it, or to
    SeriesObservations, needs a default.
    """

    added: list[BriefPart] = []
    two_axes: bool = False  # chart 0 has two axes, as in the comparison it came from
    layout: list[ItemPosition] = []  # charts and tables the user has moved


class BriefCreate(BaseModel):
    """The view to make a brief from, as shown on the indicator page."""

    series_id: str
    start: date | None = None
    end: date | None = None
    transform: Transformation = Transformation.LEVEL


class BriefFromComparison(BaseModel):
    """A comparison to make a brief from, as shown: predefined, or of chosen series."""

    comparison_id: str | None = None
    series: list[str] = Field(default=[], description="Used when there is no comparison_id.")
    view: str | None = None
    start: date | None = None
    end: date | None = None


class SeriesChoice(BaseModel):
    series_id: str
    transform: Transformation = Transformation.LEVEL


class BriefUpdate(BaseModel):
    """Changes to a brief. Anything left out stays as it is."""

    title: Title | None = None
    sections: dict[SectionId, SectionText] = Field(
        default_factory=dict,
        description="New text by section. Sending a section's generated text restores it.",
    )
    accept_draft: bool = Field(
        default=False, description="Accept the AI draft as it stands, which removes its label."
    )
    layout: list[ItemPosition] | None = Field(
        default=None,
        description="Where the charts and tables go, in order. Any left out go to the end of the "
        "trend section, so an empty list restores the original layout.",
    )


class AiDraftInfo(BaseModel):
    """Where automatically drafted text came from (Spec.md AI-4, AI-5)."""

    model: str
    created_at: datetime
    claims_left_out: int = Field(
        description="Sentences removed because they could not be checked against the figures."
    )


class BriefSection(BaseModel):
    id: SectionId
    title: str
    text: str
    generated_text: str | None = Field(
        description="The text EconBrief filled in, or null for a section the user writes."
    )
    edited: bool = Field(description="True when generated text has been changed (BRIEF-3).")
    ai_draft: AiDraftInfo | None = Field(
        description="Set while the text is an AI draft that the user has not edited or accepted."
    )


class BriefSeries(BaseModel):
    """A series in a brief, as listed above its text."""

    series_id: str
    transform: Transformation
    label: str
    subtitle: str
    indicator_id: str
    retrieved_at: datetime | None


class BriefSummary(BaseModel):
    id: str
    title: str
    indicator_id: str
    indicator_name: str
    created_at: datetime
    updated_at: datetime


class BriefDetail(BriefSummary):
    sections: list[BriefSection]
    series: list[BriefSeries]
    charts: list[dict[str, Any]] = Field(description="Vega-Lite specs.")
    tables: list[CombinedTable] = Field(
        description="The latest periods, in one table for each frequency."
    )
    layout: list[BriefItem] = Field(description="Where every chart and table goes, in order.")
    layout_changed: bool = Field(description="True when a chart or table has been moved.")
    guidance_awaiting_review: bool
    data_changed: bool = Field(
        description="True when the same view would now show different figures."
    )
