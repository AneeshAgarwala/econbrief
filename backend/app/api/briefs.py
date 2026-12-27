"""Indicator briefs: create, edit, list, delete and export (Spec.md BRIEF-1 to BRIEF-8)."""

from fastapi import APIRouter, HTTPException, Response

from app.api.deps import DrafterDep, SessionDep
from app.schemas.briefs import (
    BriefCreate,
    BriefDetail,
    BriefFromComparison,
    BriefSummary,
    BriefUpdate,
    SeriesChoice,
)
from app.services import briefs
from app.services.briefs import (
    BriefLayoutError,
    BriefSeriesError,
    EmptyBriefError,
    NothingPassedError,
    SectionInUseError,
)
from app.services.catalogue import NotFoundError
from app.services.custom_comparisons import IncompatibleSelectionError
from app.services.llm.client import DraftingError
from app.services.series import InvalidRangeError
from app.services.transforms import Transformation, TransformationNotAvailableError

router = APIRouter(prefix="/briefs", tags=["briefs"])


@router.get("", summary="List saved briefs")
def list_briefs(session: SessionDep) -> list[BriefSummary]:
    """Every saved brief, most recently changed first."""
    return briefs.list_briefs(session)


@router.post("", summary="Create a brief", status_code=201)
def create_brief(request: BriefCreate, session: SessionDep) -> BriefDetail:
    """A brief of the view given, with sections 1 to 4 and 8 filled in.

    It keeps the figures it was created with, even if the source later revises them.
    """
    try:
        return briefs.create_brief(session, request)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (EmptyBriefError, InvalidRangeError, TransformationNotAvailableError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/from-comparison", summary="Create a brief from a comparison", status_code=201)
def create_from_comparison(request: BriefFromComparison, session: SessionDep) -> BriefDetail:
    """A brief of every series in the comparison, with the same chart and range."""
    try:
        return briefs.create_from_comparison(session, request)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (EmptyBriefError, InvalidRangeError, IncompatibleSelectionError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/{brief_id}/series", summary="Add a series to a brief")
def add_series(brief_id: str, choice: SeriesChoice, session: SessionDep) -> BriefDetail:
    """The series joins the chart of the same kind of values, or gets its own.

    Its figures are saved as they are now. Text the user has edited is kept.
    """
    try:
        return briefs.add_series(session, brief_id, choice)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (BriefSeriesError, EmptyBriefError, TransformationNotAvailableError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.delete("/{brief_id}/series/{series_id}", summary="Remove a series from a brief")
def remove_series(
    brief_id: str,
    series_id: str,
    session: SessionDep,
    transform: Transformation = Transformation.LEVEL,
) -> BriefDetail:
    """An AI draft that has not been edited or accepted is cleared, as it may describe it."""
    try:
        choice = SeriesChoice(series_id=series_id, transform=transform)
        return briefs.remove_series(session, brief_id, choice)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except BriefSeriesError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("/{brief_id}", summary="Get a brief")
def get_brief(brief_id: str, session: SessionDep) -> BriefDetail:
    try:
        return briefs.get_brief(session, brief_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.patch("/{brief_id}", summary="Edit a brief")
def update_brief(brief_id: str, changes: BriefUpdate, session: SessionDep) -> BriefDetail:
    """Change the title, the text of any section, or where the charts and tables go."""
    try:
        return briefs.update_brief(session, brief_id, changes)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except BriefLayoutError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.post("/{brief_id}/draft", summary="Draft what the data shows")
def draft_facts(brief_id: str, session: SessionDep, drafter: DrafterDep) -> BriefDetail:
    """Fill in "What the data shows" with a model's sentences that passed the claim checker.

    The model is sent the brief's figures, never the user's text. Text the user wrote or
    accepted is not replaced.
    """
    try:
        return briefs.draft_facts(session, brief_id, drafter)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except SectionInUseError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except (DraftingError, NothingPassedError) as e:
        raise HTTPException(status_code=502, detail=str(e)) from e


@router.delete("/{brief_id}", summary="Delete a brief", status_code=204)
def delete_brief(brief_id: str, session: SessionDep) -> None:
    try:
        briefs.delete_brief(session, brief_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get(
    "/{brief_id}/export.zip",
    summary="Download a brief as Markdown",
    response_class=Response,
    responses={200: {"content": {"application/zip": {}}}},
)
def export_brief(brief_id: str, session: SessionDep) -> Response:
    """The Markdown file with its chart (PNG and SVG) and data (CSV)."""
    try:
        export = briefs.export_brief(session, brief_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return Response(
        content=export.content,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{export.filename}"'},
    )
