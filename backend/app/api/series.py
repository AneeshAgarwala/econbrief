"""Series endpoints: observations with a chart, and CSV download (Spec.md EXPL-1 to EXPL-5)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from app.api.deps import SessionDep
from app.schemas.catalogue import SeriesObservations, SeriesOption
from app.services import series as series_service
from app.services.catalogue import NotFoundError, list_series
from app.services.chart_export import MEDIA_TYPES, ChartFormat, render_chart
from app.services.series import InvalidRangeError
from app.services.transforms import Transformation, TransformationNotAvailableError

router = APIRouter(prefix="/series", tags=["series"])

Start = Annotated[date | None, Query(description="First period to include (inclusive).")]
End = Annotated[date | None, Query(description="Last period to include (inclusive).")]
Transform = Annotated[
    Transformation,
    Query(
        description="Level (default), % change on the previous period, or % change on a year "
        "earlier. % changes are only available for series not already in per cent."
    ),
]


@router.get("", summary="List every series")
def get_series(session: SessionDep) -> list[SeriesOption]:
    """Every series with its type, frequency and seasonal adjustment, for filtering."""
    return list_series(session)


@router.get("/{series_id}/observations", summary="Get a series' observations and chart")
def get_observations(
    series_id: str,
    session: SessionDep,
    start: Start = None,
    end: End = None,
    transform: Transform = Transformation.LEVEL,
) -> SeriesObservations:
    """Each period's current value in the range, or its % change, plus a Vega-Lite chart.

    Values are never resampled, interpolated or filled.
    """
    try:
        return series_service.get_observations(session, series_id, start, end, transform)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (InvalidRangeError, TransformationNotAvailableError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get(
    "/{series_id}/observations.csv",
    summary="Download a series as CSV",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)
def download_csv(
    series_id: str,
    session: SessionDep,
    start: Start = None,
    end: End = None,
    transform: Transform = Transformation.LEVEL,
) -> Response:
    """The values in the range after a metadata header: source, series ID, unit, seasonal
    adjustment, transformation and retrieval date."""
    try:
        export = series_service.observations_csv(session, series_id, start, end, transform)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except (InvalidRangeError, TransformationNotAvailableError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return Response(
        content=export.text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{export.filename}"'},
    )


@router.get(
    "/{series_id}/chart.{fmt}",
    summary="Download the chart as an image",
    response_class=Response,
    responses={200: {"content": {"image/png": {}, "image/svg+xml": {}}}},
)
def download_chart(
    series_id: str,
    fmt: ChartFormat,
    session: SessionDep,
    start: Start = None,
    end: End = None,
    transform: Transform = Transformation.LEVEL,
) -> Response:
    """The chart with its title, subtitle and source line (Spec.md BRIEF-5)."""
    data = get_observations(series_id, session, start, end, transform)
    return Response(
        content=render_chart(data.chart, fmt),
        media_type=MEDIA_TYPES[fmt],
        headers={"Content-Disposition": f'attachment; filename="econbrief_{series_id}.{fmt}"'},
    )
