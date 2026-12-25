"""API contract for indicator briefs (Spec.md BRIEF-1 to BRIEF-6)."""

from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Any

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
    charts: list[dict[str, Any]] = Field(description="Vega-Lite specs, for the trend section.")
    tables: list[CombinedTable] = Field(
        description="The latest periods, in one table for each frequency."
    )
    guidance_awaiting_review: bool
    data_changed: bool = Field(
        description="True when the same view would now show different figures."
    )
