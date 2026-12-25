"""Comparison endpoints: predefined comparisons and their data (Spec.md COMP-1 to COMP-3)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from app.api.deps import SessionDep
from app.schemas.comparisons import ComparisonDetail, ComparisonObservations, ComparisonSummary
from app.services import comparisons
from app.services.catalogue import NotFoundError
from app.services.chart_export import MEDIA_TYPES, ChartFormat, render_chart
from app.services.series import InvalidRangeError

router = APIRouter(prefix="/comparisons", tags=["comparisons"])


@router.get("", summary="List predefined comparisons")
def list_comparisons(
    session: SessionDep,
    indicator: Annotated[
        str | None, Query(description="Only comparisons that include this indicator.")
    ] = None,
) -> list[ComparisonSummary]:
    """All predefined comparisons, or those with a series of the given indicator."""
    if indicator is None:
        return comparisons.list_comparisons()
    return comparisons.for_indicator(session, indicator)


@router.get("/{comparison_id}", summary="Get a comparison and its views")
def get_comparison(comparison_id: str, session: SessionDep) -> ComparisonDetail:
    """The comparison's views, each with its series, units and any warning."""
    try:
        return comparisons.get_comparison(session, comparison_id)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.get("/{comparison_id}/observations", summary="Get a comparison's data and chart")
def get_observations(
    comparison_id: str,
    session: SessionDep,
    view: Annotated[str | None, Query(description="View ID; the default view if omitted.")] = None,
    start: Annotated[date | None, Query(description="First period (inclusive).")] = None,
    end: Annotated[date | None, Query(description="Last period (inclusive).")] = None,
) -> ComparisonObservations:
    """Each series' values in the range at its own frequency, plus a Vega-Lite chart.

    Nothing is resampled, interpolated or filled.
    """
    try:
        return comparisons.get_observations(session, comparison_id, view, start, end)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except InvalidRangeError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get(
    "/{comparison_id}/chart.{fmt}",
    summary="Download the chart as an image",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/svg+xml": {}}}},
)
def download_chart(
    comparison_id: str,
    fmt: ChartFormat,
    session: SessionDep,
    view: Annotated[str | None, Query(description="View ID; the default view if omitted.")] = None,
    start: Annotated[date | None, Query(description="First period (inclusive).")] = None,
    end: Annotated[date | None, Query(description="Last period (inclusive).")] = None,
) -> Response:
    """The chart with its title, subtitle and source lines (Spec.md BRIEF-5)."""
    data = get_observations(comparison_id, session, view, start, end)
    return Response(
        content=render_chart(data.chart, fmt),
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="econbrief_{comparison_id}.{fmt}"'},
    )
