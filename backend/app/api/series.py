"""Series endpoints: observations with a chart, and CSV download (Spec.md EXPL-1 to EXPL-3)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response

from app.api.deps import SessionDep
from app.schemas.catalogue import SeriesObservations
from app.services import series as series_service
from app.services.catalogue import NotFoundError
from app.services.series import InvalidRangeError

router = APIRouter(prefix="/series", tags=["series"])

Start = Annotated[date | None, Query(description="First period to include (inclusive).")]
End = Annotated[date | None, Query(description="Last period to include (inclusive).")]


@router.get("/{series_id}/observations", summary="Get a series' observations and chart")
def get_observations(
    series_id: str, session: SessionDep, start: Start = None, end: End = None
) -> SeriesObservations:
    """Each period's current value in the range, plus a Vega-Lite chart of those values.

    Values are never resampled, interpolated or filled.
    """
    try:
        return series_service.get_observations(session, series_id, start, end)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except InvalidRangeError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@router.get(
    "/{series_id}/observations.csv",
    summary="Download a series as CSV",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)
def download_csv(
    series_id: str, session: SessionDep, start: Start = None, end: End = None
) -> Response:
    """The observations in the range after a metadata header: source, series ID, unit,
    seasonal adjustment and retrieval date."""
    try:
        export = series_service.observations_csv(session, series_id, start, end)
    except NotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except InvalidRangeError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return Response(
        content=export.text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{export.filename}"'},
    )
