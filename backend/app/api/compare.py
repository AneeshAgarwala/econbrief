"""Comparison of chosen series, and its Excel export (Spec.md COMP-5, COMP-6)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from app.api.deps import SessionDep
from app.schemas.comparisons import ComparisonDetail, ComparisonObservations
from app.services import custom_comparisons
from app.services.catalogue import NotFoundError
from app.services.chart_export import MEDIA_TYPES, ChartFormat, render_chart
from app.services.custom_comparisons import IncompatibleSelectionError
from app.services.series import InvalidRangeError
from app.services.workbook import comparison_workbook

router = APIRouter(prefix="/compare", tags=["comparisons"])

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

SeriesIds = Annotated[
    list[str],
    Query(description="Two to four series IDs of the same type and seasonal adjustment."),
]
View = Annotated[str | None, Query(description="View ID; the default view if omitted.")]
Start = Annotated[date | None, Query(description="First period (inclusive).")]
End = Annotated[date | None, Query(description="Last period (inclusive).")]


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (IncompatibleSelectionError, InvalidRangeError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get("", summary="Compare chosen series")
def get_comparison(session: SessionDep, series: SeriesIds) -> ComparisonDetail:
    """The views available for these series, or 422 with the reason they cannot be compared."""
    with _http_errors():
        return custom_comparisons.get_comparison(session, series)


@router.get("/observations", summary="Get the chosen series' data and chart")
def get_observations(
    session: SessionDep, series: SeriesIds, view: View = None, start: Start = None, end: End = None
) -> ComparisonObservations:
    """Each series' values in the range at its own frequency, plus a Vega-Lite chart."""
    with _http_errors():
        return custom_comparisons.get_observations(session, series, view, start, end)


@router.get(
    "/export.xlsx",
    summary="Download the comparison as an Excel workbook",
    response_class=Response,
    responses={200: {"content": {XLSX: {}}}},
)
def download_excel(
    session: SessionDep, series: SeriesIds, view: View = None, start: Start = None, end: End = None
) -> Response:
    """An About sheet with the provenance and one sheet per series. A Combined sheet is added
    only when every series has the same frequency."""
    with _http_errors():
        data = custom_comparisons.get_observations(session, series, view, start, end)
        note = custom_comparisons.context_note(session, series)
    export = comparison_workbook(data, note)
    return Response(
        content=export.content,
        media_type=XLSX,
        headers={"Content-Disposition": f'attachment; filename="{export.filename}"'},
    )


@router.get(
    "/chart.{fmt}",
    summary="Download the chart as an image",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/svg+xml": {}}}},
)
def download_chart(
    fmt: ChartFormat,
    session: SessionDep,
    series: SeriesIds,
    view: View = None,
    start: Start = None,
    end: End = None,
) -> Response:
    """The chart with its title, subtitle and source lines (Spec.md BRIEF-5)."""
    data = get_observations(session, series, view, start, end)
    return Response(
        content=render_chart(data.chart, fmt),
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="econbrief_comparison.{fmt}"'},
    )
